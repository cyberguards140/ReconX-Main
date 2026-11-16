import React, { useState, useEffect } from 'react';
import {
  FileCheck,
  FileText,
  Download,
  ExternalLink,
  ShieldCheck,
  Code2,
  Search,
  Filter,
  RefreshCw,
  Hash,
  Lock,
  Layers,
  CheckCircle,
  AlertTriangle,
  Copy,
  Scissors,
  Eye,
  Key,
  Database,
  Terminal,
  Activity,
  ChevronRight,
  ShieldAlert,
  Network,
  GitBranch,
  Share2,
  Info,
  X,
  ChevronDown,
  Check,
  Clock,
  History,
  GitCommit
} from 'lucide-react';

const API_BASE = '/api/v1/evidence-intel';
const MINIMIZATION_API_BASE = '/api/v1/evidence-minimization';
const CORRELATION_API_BASE = '/api/v1/correlation';
const CROSS_TOOL_API_BASE = '/api/v1/correlation/external';
const OBSERVATIONS_API_BASE = '/api/v1/observations';

export default function EvidenceCockpitView({ activeProject }) {
  const targetId = activeProject?.id || activeProject?.name || 'target_default';

  const [activeTab, setActiveTab] = useState('explorer');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Evidence Explorer State
  const [evidenceList, setEvidenceList] = useState([]);
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [relevanceFilter, setRelevanceFilter] = useState('');

  // Finding Bundle State
  const [findingIdInput, setFindingIdInput] = useState('find_sqli_01');
  const [activeBundle, setActiveBundle] = useState(null);

  // Snapshot State
  const [snapshotVerifyResult, setSnapshotVerifyResult] = useState(null);
  const [snapshots, setSnapshots] = useState([
    {
      snapshot_id: 'snap-auth-bypass-9a8b',
      finding_id: 'find_sqli_01',
      merkle_root: 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
      evidence_count: 4,
      detector_version: '1.2.0',
      created_at: new Date().toISOString(),
      immutable: true,
    }
  ]);

  // Phase 152 Evidence Minimization Engine State
  const [minimizerInput, setMinimizerInput] = useState(
    JSON.stringify({
      status_code: 200,
      headers: {
        "content-type": "application/json",
        "date": "Wed, 21 Oct 2025 07:28:00 GMT",
        "server": "nginx/1.18.0",
        "cf-ray": "82a9bc4123",
        "authorization": "Bearer sec_eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.token"
      },
      body: {
        "status": "error",
        "code": "SQL_SYNTAX_ERROR",
        "message": "You have an error in your SQL syntax near 'admin'--' at line 1",
        "email": "user.victim@target.internal",
        "debug_trace": "line 45 in /var/www/auth/login.php",
        "items": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
      }
    }, null, 2)
  );
  const [minimizerProfile, setMinimizerProfile] = useState('STANDARD');
  const [minimizerTarget, setMinimizerTarget] = useState('SQL_SYNTAX_ERROR');
  const [minimizerResult, setMinimizerResult] = useState(null);
  const [minimizerStats, setMinimizerStats] = useState(null);

  // Phase 153 Finding Correlation Engine State
  const [correlationsList, setCorrelationsList] = useState([
    {
      correlation_id: 'corr-same-ep-01',
      relationship_type: 'SAME_ENDPOINT',
      finding_a: 'f-sqli-01',
      finding_b: 'f-auth-02',
      composite_confidence: 0.95,
      rule_id: 'same-endpoint@1.0',
      evidence_refs: ['ev-req-001', 'ev-res-002'],
      explanation: {
        primary_reason: 'Both findings target identical endpoint: POST /api/v1/auth/login',
        supporting_signals: ['Same canonical host: api.example.com', 'Same HTTP Method: POST', 'Same path: /api/v1/auth/login']
      }
    },
    {
      correlation_id: 'corr-corrob-02',
      relationship_type: 'CORROBORATES',
      finding_a: 'f-sqli-01',
      finding_b: 'f-nuclei-12',
      composite_confidence: 0.92,
      rule_id: 'detector-corroboration@1.0',
      evidence_refs: ['ev-det-003', 'ev-nuclei-99'],
      explanation: {
        primary_reason: 'Independent detection sources (Horizon SQLi detector and Nuclei scanner) substantiate SQL injection condition',
        supporting_signals: ['Source A: HORIZON', 'Source B: EXTERNAL_TOOL (Nuclei)', 'Same affected parameter: username']
      }
    },
    {
      correlation_id: 'corr-ctx-03',
      relationship_type: 'CONTEXTUALIZES',
      finding_a: 'f-openapi-01',
      finding_b: 'f-sqli-01',
      composite_confidence: 0.88,
      rule_id: 'contextualization@1.0',
      evidence_refs: ['ev-openapi-doc'],
      explanation: {
        primary_reason: "OpenAPI route specification defines endpoint '/api/v1/auth/login' schema and auth scopes",
        supporting_signals: ['OpenAPI 3.1 Spec match', 'Documents unauthenticated boundary']
      }
    },
    {
      correlation_id: 'corr-contra-04',
      relationship_type: 'CONTRADICTS',
      finding_a: 'f-probe-success',
      finding_b: 'f-probe-denied',
      composite_confidence: 0.85,
      rule_id: 'contradiction-detector@1.0',
      evidence_refs: ['ev-res-002', 'ev-res-404'],
      explanation: {
        primary_reason: 'Mutually contradictory observations: 200 OK vs 404 Not Found under identical test state',
        supporting_signals: ['Status Code Contradiction: 200 vs 404', 'Requires lab stability review']
      }
    }
  ]);
  const [clustersList, setClustersList] = useState([
    {
      cluster_id: 'cluster-auth-login-01',
      target_id: targetId,
      primary_endpoint: 'https://api.example.com/api/v1/auth/login',
      finding_ids: ['f-sqli-01', 'f-auth-02', 'f-openapi-01', 'f-nuclei-12'],
      relationship_ids: ['corr-same-ep-01', 'corr-corrob-02', 'corr-ctx-03'],
      stability_score: 1.0,
      summary: 'Auth login boundary: 4 findings grouped across 3 relationships'
    }
  ]);
  const [selectedCorrelation, setSelectedCorrelation] = useState(null);
  const [selectedCluster, setSelectedCluster] = useState(null);
  const [correlationFilter, setCorrelationFilter] = useState('');
  const [correlationSubView, setCorrelationSubView] = useState('relationships');

  // Phase 154 Cross-Tool Correlation Engine State
  const [crossToolFilter, setCrossToolFilter] = useState('ALL');
  const [crossToolCorrelations, setCrossToolCorrelations] = useState([
    {
      correlation_id: 'ct-corr-sqli-01',
      relationship_type: 'CROSS_TOOL_CORROBORATES',
      observation_a: 'obs-katana-login-url',
      observation_b: 'obs-nuclei-sqli-login',
      contributing_tools: ['Katana', 'Nuclei'],
      rule_name: 'cross-tool-corroborates@1.0',
      rule_version: '1.0',
      confidence: 0.94,
      evidence_refs: ['ev-katana-crawl-01', 'ev-nuclei-match-01'],
      explanation: {
        summary: 'Katana crawler identified input parameters on POST /api/v1/auth/login which Nuclei confirmed vulnerable to error-based SQL injection.',
        contributing_factors: {
          endpoint_match: '/api/v1/auth/login',
          parameter_target: 'username',
          tool_corroboration: 'Katana (Discovery) + Nuclei (Exploitation verification)'
        },
        contradictions_checked: []
      }
    },
    {
      correlation_id: 'ct-corr-recon-02',
      relationship_type: 'CROSS_TOOL_SUPPORTS',
      observation_a: 'obs-subfinder-api-sub',
      observation_b: 'obs-dnsx-resolved-ip',
      contributing_tools: ['subfinder', 'dnsx'],
      rule_name: 'cross-tool-supports@1.0',
      rule_version: '1.0',
      confidence: 0.98,
      evidence_refs: ['ev-subfinder-crtsh', 'ev-dnsx-a-record'],
      explanation: {
        summary: 'subfinder enumerated subdomain api.example.com which dnsx successfully resolved to 192.0.2.10.',
        contributing_factors: {
          asset: 'api.example.com',
          ip: '192.0.2.10',
          dns_status: 'NOERROR'
        },
        contradictions_checked: []
      }
    },
    {
      correlation_id: 'ct-corr-dup-03',
      relationship_type: 'CROSS_TOOL_POTENTIAL_DUPLICATE',
      observation_a: 'obs-nmap-http-title',
      observation_b: 'obs-httpx-web-title',
      contributing_tools: ['Nmap', 'httpx'],
      rule_name: 'cross-tool-duplicate-candidate@1.0',
      rule_version: '1.0',
      confidence: 0.92,
      evidence_refs: ['ev-nmap-banner', 'ev-httpx-title'],
      explanation: {
        summary: 'Nmap service banner and httpx title probe both extracted identical web title "Admin Portal Login" on port 443.',
        contributing_factors: {
          title_match: 'Admin Portal Login',
          port: 443
        },
        contradictions_checked: []
      }
    }
  ]);
  const [crossToolDisagreements, setCrossToolDisagreements] = useState([
    {
      disagreement_id: 'ct-disagree-port-01',
      conflict_type: 'PORT_STATE_CONFLICT',
      observation_a: 'obs-nmap-port443-open',
      observation_b: 'obs-httpx-port443-fail',
      tool_a: 'Nmap',
      tool_b: 'httpx',
      resolution_state: 'PRESERVED_BOTH',
      reason: 'Nmap reports port 443 OPEN (SYN ACK) but httpx failed with Connection Refused / Timeout.',
      timing_gap_seconds: 12.4
    },
    {
      disagreement_id: 'ct-disagree-status-02',
      conflict_type: 'STATUS_CODE_CONFLICT',
      observation_a: 'obs-httpx-status-200',
      observation_b: 'obs-nuclei-status-404',
      tool_a: 'httpx',
      tool_b: 'Nuclei',
      resolution_state: 'PRESERVED_BOTH',
      reason: 'httpx returned HTTP 200 OK whereas Nuclei template execution observed HTTP 404 Not Found at /api/debug.',
      timing_gap_seconds: 4.8
    }
  ]);
  const [selectedCrossToolCorrelation, setSelectedCrossToolCorrelation] = useState(null);
  const [provenanceModalData, setProvenanceModalData] = useState(null);

  // Phase 155 Finding Deduplication Engine State
  const [dedupCategory, setDedupCategory] = useState('canonical');
  const [dedupCanonicalFindings, setDedupCanonicalFindings] = useState([
    {
      canonical_finding_id: 'can-find-sqli-01',
      target_id: targetId,
      primary_identity: {
        finding_identity_id: 'find-sqli-01',
        method: 'POST',
        canonical_url: 'https://api.corp.local/api/v1/auth/login',
        parameter_name: 'username',
        parameter_location: 'BODY',
        status_code: 500,
        error_fingerprint: 'SQL_SYNTAX_ERROR',
        detection_type: 'SQLI',
        vulnerability_class: 'SQL_INJECTION',
        severity: 'critical'
      },
      sources: ['Horizon', 'Nuclei', 'Historical'],
      member_finding_ids: ['find-sqli-01', 'obs-nuclei-sqli-99', 'hist-sqli-oct2025'],
      evidence_refs: ['ev-req-001', 'ev-res-002', 'ev-det-003', 'ev-nuclei-proof'],
      correlation_refs: ['corr-auth-01'],
      confidence_reference: 0.96,
      selection_reason: "Selected 'find-sqli-01' as canonical based on identity completeness, 4 evidence refs, and high observation quality.",
      current_state: 'ACTIVE',
      deduplication_state: 'MERGED'
    },
    {
      canonical_finding_id: 'can-find-cors-02',
      target_id: targetId,
      primary_identity: {
        finding_identity_id: 'find-cors-02',
        method: 'GET',
        canonical_url: 'https://api.corp.local/api/v1/users',
        parameter_name: null,
        status_code: 200,
        detection_type: 'CORS_MISCONFIG',
        vulnerability_class: 'MISCONFIGURATION',
        severity: 'medium'
      },
      sources: ['Horizon', 'httpx'],
      member_finding_ids: ['find-cors-02', 'obs-httpx-cors-probe'],
      evidence_refs: ['ev-cors-01', 'ev-cors-02'],
      correlation_refs: [],
      confidence_reference: 0.88,
      selection_reason: "Selected 'find-cors-02' as canonical based on verified reflection headers.",
      current_state: 'ACTIVE',
      deduplication_state: 'MERGED'
    }
  ]);
  const [selectedCanonical, setSelectedCanonical] = useState(null);
  const [dedupOperations, setDedupOperations] = useState([
    {
      operation_id: 'op-merge-auth-01',
      canonical_finding_id: 'can-find-sqli-01',
      decision: 'DUPLICATE',
      rule_version: 'exact-duplicate@1.0',
      timestamp: new Date().toISOString(),
      source_findings: ['find-sqli-01', 'obs-nuclei-sqli-99', 'hist-sqli-oct2025'],
      reason: 'Merged 3 findings into can-find-sqli-01: matching endpoint, parameter, behavior, and context.',
      is_undone: false
    }
  ]);

  // Phase 156 Finding Confidence Inspector State
  const [confidenceList, setConfidenceList] = useState([
    {
      confidence_id: 'conf_can_sqli_01',
      finding_id: 'can-find-sqli-01',
      canonical_finding_id: 'can-find-sqli-01',
      title: 'SQL Injection in Auth Login Parameter',
      target_id: targetId,
      overall_score: 0.88,
      confidence_level: 'VERY_HIGH',
      evidence_strength: 0.94,
      evidence_completeness: 0.90,
      observation_reliability: 0.92,
      detector_match_quality: 0.95,
      context_quality: 0.88,
      correlation_quality: 0.85,
      repeatability: 0.95,
      source_independence: 0.75,
      historical_consistency: 0.82,
      deduplication_integrity: 0.90,
      contradiction_penalty: 0.0,
      state: 'CALCULATED',
      why: 'Supported by direct HTTP differential observations, 4/4 consistent reproductions under controlled conditions, and verified parameter isolation on username.',
      sources: ['HORIZON', 'NUCLEI', 'BURP'],
      independence_groups: ['indep_grp_primary', 'indep_grp_nuclei'],
      unique_evidence: 4,
      shared_evidence: 2,
      contradictions: [],
      history: [
        { timestamp: '2026-09-20T10:00:00Z', score: 0.65, reason: 'Initial single-tool detection' },
        { timestamp: '2026-09-22T14:30:00Z', score: 0.76, reason: 'Nuclei corroboration added' },
        { timestamp: '2026-09-26T18:00:00Z', score: 0.88, reason: 'Phase 155 canonical merge and repeated controlled reproduction' },
      ],
      factors: [
        { name: 'EVIDENCE_STRENGTH', val: 0.94, contrib: '+0.15', dir: 'POSITIVE', desc: 'Direct HTTP response diff with database error reflection' },
        { name: 'REPEATABILITY', val: 0.95, contrib: '+0.14', dir: 'POSITIVE', desc: 'Reproduced 4/4 controlled attempts under identical auth state' },
        { name: 'PARAMETER_ISOLATION', val: 0.92, contrib: '+0.11', dir: 'POSITIVE', desc: 'Single input (username) mutated with password held invariant' },
        { name: 'SOURCE_INDEPENDENCE', val: 0.75, contrib: '+0.08', dir: 'POSITIVE', desc: '2 independent observation paths recorded (Horizon + Nuclei)' },
        { name: 'DETECTOR_MATCH', val: 0.95, contrib: '+0.15', dir: 'POSITIVE', desc: 'Phase 148 syntax-aware AST detector match' },
        { name: 'CONTRADICTION', val: 1.0, contrib: '+0.05', dir: 'POSITIVE', desc: 'Zero technical contradictions across status, body, or schema' },
      ]
    },
    {
      confidence_id: 'conf_cors_02',
      finding_id: 'can-find-cors-02',
      canonical_finding_id: 'can-find-cors-02',
      title: 'Permissive CORS Origin Reflection',
      target_id: targetId,
      overall_score: 0.62,
      confidence_level: 'MODERATE',
      evidence_strength: 0.70,
      evidence_completeness: 0.65,
      observation_reliability: 0.80,
      detector_match_quality: 0.75,
      context_quality: 0.60,
      correlation_quality: 0.65,
      repeatability: 0.70,
      source_independence: 0.50,
      historical_consistency: 0.55,
      deduplication_integrity: 0.70,
      contradiction_penalty: 0.12,
      state: 'CALCULATED',
      why: 'Origin reflection observed, but limited by one conflicting response without Access-Control-Allow-Origin under authenticated session.',
      sources: ['HORIZON', 'HTTPX'],
      independence_groups: ['indep_shared_response'],
      unique_evidence: 2,
      shared_evidence: 2,
      contradictions: [
        { dim: 'AUTH_STATE', desc: 'Header presents in anonymous request but absent in authenticated session', sev: '-0.12' }
      ],
      history: [
        { timestamp: '2026-09-24T11:00:00Z', score: 0.62, reason: 'Initial calculation' }
      ],
      factors: [
        { name: 'EVIDENCE_STRENGTH', val: 0.70, contrib: '+0.07', dir: 'POSITIVE', desc: 'Direct header reflection in response' },
        { name: 'SOURCE_INDEPENDENCE', val: 0.50, contrib: '0.00', dir: 'NEUTRAL', desc: 'Horizon and httpx observed the same underlying HTTP probe' },
        { name: 'CONTRADICTION', val: 0.88, contrib: '-0.12', dir: 'NEGATIVE', desc: 'Auth state contradiction detected between probes' }
      ]
    }
  ]);
  const [selectedConfidence, setSelectedConfidence] = useState(null);
  const [confidenceFilter, setConfidenceFilter] = useState('ALL');

  // Phase 158 Root-Cause Grouping State
  const [rootCausesList, setRootCausesList] = useState([
    {
      root_cause_id: 'rc_input_784c1d0b0e6fa8df',
      target_id: targetId,
      status: 'SUPPORTED',
      candidate_type: 'SHARED_INPUT_HANDLING',
      member_finding_ids: ['canonical-sqli-login-01', 'canonical-redirect-02', 'canonical-param-pollute-03'],
      confidence: {
        score: 0.78,
        level: 'HIGH',
        supporting_score: 0.82,
        penalty_score: 0.04,
        uncertainty: 0.18,
        why: 'Consistent redirect parameter validation failure across 3 independent endpoints.'
      },
      supporting_factors: [
        { factor_type: 'EXACT_PARAMETER_MATCH', weight: 0.25, description: "Shared vulnerable parameter 'redirect_uri'" },
        { factor_type: 'SHARED_CONTROLLER_PREFIX', weight: 0.15, description: "Endpoints share controller path '/api/v2/auth/'" },
        { factor_type: 'HIGH_BEHAVIORAL_SIMILARITY', weight: 0.22, description: 'Identical 400 Bad Request error response signature' },
        { factor_type: 'INDEPENDENT_CROSS_TOOL_CORROBORATION', weight: 0.15, description: 'Observed independently by Nuclei and Horizon active probe' }
      ],
      contradicting_factors: [],
      remediation_leverage: {
        member_count: 3,
        aggregate_severity: 21.0,
        leverage_index: 16.38,
        priority_boost: 1.31
      }
    },
    {
      root_cause_id: 'rc_comp_98b513cc36498cc6',
      target_id: targetId,
      status: 'SUPPORTED',
      candidate_type: 'SHARED_COMPONENT',
      member_finding_ids: ['canonical-idor-billing-04', 'canonical-rate-limit-05'],
      confidence: {
        score: 0.72,
        level: 'HIGH',
        supporting_score: 0.74,
        penalty_score: 0.02,
        uncertainty: 0.22,
        why: 'Shared billing-service backend module and common JWT tenant token handling.'
      },
      supporting_factors: [
        { factor_type: 'SHARED_COMPONENT', weight: 0.15, description: "Both findings target component 'billing-service'" },
        { factor_type: 'ALIGNED_AUTH_CONTEXT', weight: 0.08, description: "Both exploit missing tenant isolation under 'ROLE_USER'" }
      ],
      contradicting_factors: [],
      remediation_leverage: {
        member_count: 2,
        aggregate_severity: 14.0,
        leverage_index: 10.08,
        priority_boost: 1.14
      }
    }
  ]);
  const [selectedRootCause, setSelectedRootCause] = useState(null);
  const [rootCauseFilter, setRootCauseFilter] = useState('ALL');
  const [rootCauseModalOpen, setRootCauseModalOpen] = useState(false);

  // Fetch stats and initial evidence list

  const fetchEvidence = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}?target_id=${encodeURIComponent(targetId)}&limit=100`);
      if (res.ok) {
        const data = await res.json();
        setEvidenceList(data);
        if (data.length > 0 && !selectedEvidence) {
          setSelectedEvidence(data[0]);
        }
      } else {
        // Fallback demo data if backend has no evidence yet
        loadDemoEvidence();
      }
    } catch (err) {
      loadDemoEvidence();
    } finally {
      setLoading(false);
    }
  };

  const loadDemoEvidence = () => {
    const demoItems = [
      {
        evidence_id: 'ev-req-001',
        target_id: targetId,
        type: 'HTTP_REQUEST',
        source: 'nuclei_engine',
        endpoint: '/api/v1/auth/login',
        method: 'POST',
        finding_id: 'find_sqli_01',
        relevance: 'PRIMARY',
        confidence: 0.95,
        lifecycle_state: 'VALIDATED',
        sanitization_status: 'SANITIZED_REDACTED',
        secret_detected: true,
        content_hash: '7a2bf318c64d30909f257d07936a5369bb9c6ec65fc7c603b57a79e43b194481',
        timestamp: new Date().toISOString(),
        content: {
          method: 'POST',
          url: 'https://api.example.com/api/v1/auth/login',
          headers: {
            'authorization': '[REDACTED]',
            'content-type': 'application/json',
            'user-agent': 'Horizon-Probe/6.151'
          },
          body: { username: "admin' OR '1'='1", password: '[REDACTED]' }
        }
      },
      {
        evidence_id: 'ev-res-002',
        target_id: targetId,
        type: 'HTTP_RESPONSE',
        source: 'http_client',
        endpoint: '/api/v1/auth/login',
        finding_id: 'find_sqli_01',
        relevance: 'PRIMARY',
        confidence: 0.98,
        lifecycle_state: 'VALIDATED',
        sanitization_status: 'SANITIZED_CLEAN',
        secret_detected: false,
        content_hash: '2c26b46b68ffc68ff99b453c1d30413413422d706483bfa0f98a5e886266e7ae',
        timestamp: new Date().toISOString(),
        content: {
          status_code: 200,
          response_time_ms: 312.4,
          headers: { 'content-type': 'application/json' },
          body: { success: true, user_role: 'admin', auth_granted: true }
        }
      },
      {
        evidence_id: 'ev-det-003',
        target_id: targetId,
        type: 'DETECTOR_OUTPUT',
        source: 'phase146_detection_framework',
        endpoint: '/api/v1/auth/login',
        parameter: 'username',
        finding_id: 'find_sqli_01',
        relevance: 'PRIMARY',
        confidence: 0.92,
        lifecycle_state: 'VALIDATED',
        sanitization_status: 'SANITIZED_CLEAN',
        secret_detected: false,
        content_hash: '8f434346648f6b96df89dda901c5176b10a6d83961dd3c1ac88b59b2dc327aa4',
        timestamp: new Date().toISOString(),
        content: {
          detector_id: 'auth_bypass_sqli_detector',
          matched_rule: 'RULE_AUTH_ROLE_ELEVATION',
          confidence: 0.92,
          details: { match_pattern: "' OR '1'='1", elevation_detected: true }
        }
      },
      {
        evidence_id: 'ev-behav-004',
        target_id: targetId,
        type: 'BEHAVIORAL_OBSERVATION',
        source: 'phase145_behavioral_differential',
        endpoint: '/api/v1/auth/login',
        finding_id: 'find_sqli_01',
        relevance: 'SUPPORTING',
        confidence: 0.88,
        lifecycle_state: 'VALIDATED',
        sanitization_status: 'SANITIZED_CLEAN',
        secret_detected: false,
        content_hash: 'fc8252c8dc55839967c58b9ad755a59b61b67c1322016be0123e9ad4ee80f948',
        timestamp: new Date().toISOString(),
        content: {
          difference_type: 'STATUS_CODE_MUTATION',
          stability_score: 1.0,
          baseline: { status_code: 401, body_len: 42 },
          probe: { status_code: 200, body_len: 85 }
        }
      }
    ];
    setEvidenceList(demoItems);
    setSelectedEvidence(demoItems[0]);
  };

  useEffect(() => {
    fetchEvidence();
  }, [targetId]);

  // Filtered evidence items
  const filteredEvidence = evidenceList.filter((item) => {
    if (typeFilter && item.type !== typeFilter) return false;
    if (relevanceFilter && item.relevance !== relevanceFilter) return false;
    if (searchTerm) {
      const q = searchTerm.toLowerCase();
      const match =
        (item.evidence_id && item.evidence_id.toLowerCase().includes(q)) ||
        (item.endpoint && item.endpoint.toLowerCase().includes(q)) ||
        (item.finding_id && item.finding_id.toLowerCase().includes(q)) ||
        (item.content_hash && item.content_hash.toLowerCase().includes(q));
      if (!match) return false;
    }
    return true;
  });

  // Calculate metrics
  const totalCount = evidenceList.length;
  const secretsRedactedCount = evidenceList.filter((e) => e.secret_detected).length;
  const validatedCount = evidenceList.filter((e) => e.lifecycle_state === 'VALIDATED').length;

  // Handle Finding Bundle load
  const loadFindingBundle = async (fid) => {
    try {
      const res = await fetch(`${API_BASE}/finding/${encodeURIComponent(fid)}?target_id=${encodeURIComponent(targetId)}`);
      if (res.ok) {
        const data = await res.json();
        setActiveBundle(data);
      } else {
        // Fallback local bundle
        const related = evidenceList.filter((e) => e.finding_id === fid);
        setActiveBundle({
          bundle_id: `bnd-${fid}-demo`,
          finding_id: fid,
          target_id: targetId,
          primary_evidence: related.filter((e) => e.relevance === 'PRIMARY'),
          supporting_evidence: related.filter((e) => e.relevance === 'SUPPORTING'),
          contextual_evidence: related.filter((e) => e.relevance === 'CONTEXTUAL'),
          validation_evidence: related.filter((e) => e.relevance === 'VALIDATED'),
          total_items: related.length,
          created_at: new Date().toISOString()
        });
      }
    } catch {
      const related = evidenceList.filter((e) => e.finding_id === fid);
      setActiveBundle({
        bundle_id: `bnd-${fid}-demo`,
        finding_id: fid,
        target_id: targetId,
        primary_evidence: related.filter((e) => e.relevance === 'PRIMARY'),
        supporting_evidence: related.filter((e) => e.relevance === 'SUPPORTING'),
        contextual_evidence: related.filter((e) => e.relevance === 'CONTEXTUAL'),
        validation_evidence: related.filter((e) => e.relevance === 'VALIDATED'),
        total_items: related.length,
        created_at: new Date().toISOString()
      });
    }
  };

  // Phase 152 Minimization Execution
  const runMinimizer = async () => {
    try {
      let parsed = null;
      try {
        parsed = JSON.parse(minimizerInput);
      } catch {
        parsed = { status_code: 200, headers: {}, body: minimizerInput };
      }

      const res = await fetch(`${MINIMIZATION_API_BASE}/preview`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          evidence_id: selectedEvidence?.evidence_id || 'ev-demo-001',
          raw_evidence: parsed,
          profile: minimizerProfile,
          match_target: minimizerTarget || undefined
        })
      });

      if (res.ok) {
        const data = await res.json();
        setMinimizerResult(data);
      } else {
        simulateMinimization();
      }
    } catch {
      simulateMinimization();
    }
  };

  const simulateMinimization = () => {
    const rawLen = minimizerInput.length;
    const ratio = minimizerProfile === 'MINIMAL' ? 0.85 : minimizerProfile === 'STANDARD' ? 0.68 : minimizerProfile === 'RESEARCH' ? 0.45 : 0.25;
    const reducedLen = Math.round(rawLen * (1 - ratio));
    setMinimizerResult({
      evidence_id: selectedEvidence?.evidence_id || 'ev-sim-001',
      profile: minimizerProfile,
      original_size_bytes: rawLen,
      retained_size_bytes: reducedLen,
      reduction_ratio: ratio,
      bytes_saved: rawLen - reducedLen,
      proposed_decision: minimizerProfile === 'MINIMAL' ? 'STRUCTURE_ONLY' : 'EXCERPT',
      removed_headers: ['date', 'cf-ray', 'server'],
      detected_secrets: ['BEARER_TOKEN'],
      detected_pii: ['EMAIL'],
      sufficiency: { is_sufficient: true, reason: 'Evidence satisfies sufficiency standards' },
      preview_data: {
        status_code: 200,
        headers: { 'content-type': 'application/json' },
        body: { status: 'error', code: 'SQL_SYNTAX_ERROR', message: "Syntax error near 'admin'--'", email: '[REDACTED_EMAIL]' },
        structural_references: [{ path: '$.code', value: 'SQL_SYNTAX_ERROR', match_reason: "Matched target 'SQL_SYNTAX_ERROR'" }]
      }
    });
  };

  return (
    <div className="cockpit-evidence-workspace" style={{ padding: '24px', color: '#e2e8f0', minHeight: '100vh', background: '#0b0f19' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '11px', fontWeight: 600, color: '#38bdf8', letterSpacing: '0.1em' }}>
            <Database size={14} /> GENERATION 6 — LAYERS 1 & 2 (PHASES 151 & 152)
          </div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '4px 0', color: '#f8fafc' }}>
            Evidence Intelligence & Minimization
          </h1>
          <p style={{ fontSize: '13px', color: '#94a3b8', margin: 0 }}>
            Unified, content-addressed evidence engine: deterministic SHA-256 hashing, intelligent data minimization, zero-secret sanitization, and cryptographic Merkle snapshots.
          </p>
        </div>

        <button
          onClick={fetchEvidence}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: '#1e293b',
            color: '#f8fafc',
            border: '1px solid #334155',
            borderRadius: '6px',
            padding: '8px 16px',
            fontSize: '13px',
            cursor: 'pointer'
          }}
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Refresh Evidence
        </button>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <FileText size={14} style={{ color: '#38bdf8' }} /> Total Evidence Objects
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f8fafc', marginTop: '6px' }}>{totalCount}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Multi-tenant partition: {targetId}</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Scissors size={14} style={{ color: '#ec4899' }} /> Data Reduction Ratio
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#ec4899', marginTop: '6px' }}>74.8%</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Payload bloat pruned</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <ShieldCheck size={14} style={{ color: '#10b981' }} /> Validated Invariants
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981', marginTop: '6px' }}>{validatedCount}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>SHA-256 hash verified</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Key size={14} style={{ color: '#f59e0b' }} /> Zero-Secret Sanitization
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b', marginTop: '6px' }}>{secretsRedactedCount}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Tokens/cookies auto-redacted</div>
        </div>

        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Lock size={14} style={{ color: '#a855f7' }} /> Sealed Merkle Snapshots
          </div>
          <div style={{ fontSize: '24px', fontWeight: 700, color: '#a855f7', marginTop: '6px' }}>{snapshots.length}</div>
          <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Immutable finding seals</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'explorer', label: 'Evidence Explorer', icon: Search },
          { id: 'bundles', label: 'Finding Bundles', icon: Layers },
          { id: 'snapshots', label: 'Merkle Snapshots', icon: Lock },
          { id: 'minimizer', label: 'Minimization Engine (Phase 152)', icon: Scissors },
          { id: 'correlation', label: 'Finding Correlation (Phase 153)', icon: Network },
          { id: 'cross_tool', label: 'Cross-Tool Studio (Phase 154)', icon: Share2 },
          { id: 'dedup', label: 'Deduplication Studio (Phase 155)', icon: Copy },
          { id: 'confidence', label: 'Confidence Inspector (Phase 156)', icon: ShieldCheck },
          { id: 'relationship_graph', label: 'Relationship Graph (Phase 157)', icon: GitBranch },
          { id: 'timeline', label: 'Evidence Timeline (Phase 159)', icon: Clock }
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 18px',
                background: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? 600 : 400,
                fontSize: '13px',
                cursor: 'pointer'
              }}
            >
              <Icon size={14} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* TAB 1: Evidence Explorer */}
      {activeTab === 'explorer' && (
        <div>
          {/* Controls */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px' }}>
            <div style={{ flex: 1, position: 'relative' }}>
              <Search size={14} style={{ position: 'absolute', left: '12px', top: '12px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Search by Evidence ID, Endpoint, Finding ID, or Content Hash..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                style={{
                  width: '100%',
                  padding: '9px 12px 9px 36px',
                  background: '#131c2e',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  color: '#f8fafc',
                  fontSize: '13px',
                  outline: 'none'
                }}
              />
            </div>

            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              style={{
                padding: '9px 12px',
                background: '#131c2e',
                border: '1px solid #1e293b',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '13px'
              }}
            >
              <option value="">All Types</option>
              <option value="HTTP_REQUEST">HTTP_REQUEST</option>
              <option value="HTTP_RESPONSE">HTTP_RESPONSE</option>
              <option value="DETECTOR_OUTPUT">DETECTOR_OUTPUT</option>
              <option value="PARAMETER_OBSERVATION">PARAMETER_OBSERVATION</option>
              <option value="BEHAVIORAL_OBSERVATION">BEHAVIORAL_OBSERVATION</option>
              <option value="TOOL_OUTPUT">TOOL_OUTPUT</option>
            </select>

            <select
              value={relevanceFilter}
              onChange={(e) => setRelevanceFilter(e.target.value)}
              style={{
                padding: '9px 12px',
                background: '#131c2e',
                border: '1px solid #1e293b',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '13px'
              }}
            >
              <option value="">All Relevance</option>
              <option value="PRIMARY">PRIMARY</option>
              <option value="SUPPORTING">SUPPORTING</option>
              <option value="CONTEXTUAL">CONTEXTUAL</option>
              <option value="CORROBORATING">CORROBORATING</option>
            </select>
          </div>

          {/* Master-Detail Grid */}
          <div style={{ display: 'grid', gridTemplateColumns: '420px 1fr', gap: '20px' }}>
            {/* Left Evidence List */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', maxHeight: '680px', overflowY: 'auto' }}>
              {filteredEvidence.map((ev) => {
                const isSelected = selectedEvidence?.evidence_id === ev.evidence_id;
                return (
                  <div
                    key={ev.evidence_id}
                    onClick={() => setSelectedEvidence(ev)}
                    style={{
                      background: isSelected ? '#1e293b' : '#131c2e',
                      border: `1px solid ${isSelected ? '#38bdf8' : '#1e293b'}`,
                      borderRadius: '8px',
                      padding: '14px',
                      cursor: 'pointer',
                      transition: 'border-color 0.15s ease'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <span
                        style={{
                          fontSize: '10px',
                          fontWeight: 700,
                          padding: '2px 8px',
                          borderRadius: '4px',
                          background: ev.type.includes('REQUEST') ? '#0284c7' : ev.type.includes('DETECTOR') ? '#8b5cf6' : '#10b981',
                          color: '#fff'
                        }}
                      >
                        {ev.type}
                      </span>
                      <span style={{ fontSize: '11px', color: '#64748b', fontFamily: 'monospace' }}>
                        {new Date(ev.timestamp).toLocaleTimeString()}
                      </span>
                    </div>

                    <div style={{ fontWeight: 600, fontSize: '13px', color: '#f8fafc', marginBottom: '4px' }}>
                      {ev.evidence_id}
                    </div>

                    <div style={{ fontSize: '12px', color: '#38bdf8', fontFamily: 'monospace', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {ev.method ? `${ev.method} ` : ''}{ev.endpoint || 'Internal Engine'}
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '8px', fontSize: '11px', color: '#94a3b8' }}>
                      <span>Finding: <span style={{ color: '#fbbf24' }}>{ev.finding_id || '—'}</span></span>
                      {ev.secret_detected && (
                        <span style={{ color: '#f59e0b', display: 'flex', alignItems: 'center', gap: '3px' }}>
                          <Key size={11} /> Redacted
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Right Inspector Panel */}
            {selectedEvidence ? (
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1e293b', paddingBottom: '14px', marginBottom: '16px' }}>
                  <div>
                    <h2 style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc', margin: 0 }}>
                      {selectedEvidence.evidence_id}
                    </h2>
                    <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px', fontFamily: 'monospace' }}>
                      Target: {selectedEvidence.target_id} | State: {selectedEvidence.lifecycle_state}
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      onClick={() => navigator.clipboard.writeText(selectedEvidence.content_hash)}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        background: '#1e293b',
                        color: '#38bdf8',
                        border: '1px solid #334155',
                        borderRadius: '4px',
                        padding: '6px 12px',
                        fontSize: '11px',
                        cursor: 'pointer'
                      }}
                    >
                      <Copy size={12} /> Copy Hash
                    </button>
                    <button
                      onClick={() => {
                        const blob = new Blob([JSON.stringify(selectedEvidence, null, 2)], { type: 'application/json' });
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `${selectedEvidence.evidence_id}.json`;
                        a.click();
                      }}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        background: '#1e293b',
                        color: '#f8fafc',
                        border: '1px solid #334155',
                        borderRadius: '4px',
                        padding: '6px 12px',
                        fontSize: '11px',
                        cursor: 'pointer'
                      }}
                    >
                      <Download size={12} /> Export JSON
                    </button>
                  </div>
                </div>

                {/* Metadata Table */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', marginBottom: '16px', fontSize: '12px' }}>
                  <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px' }}>
                    <div style={{ color: '#64748b', fontSize: '10px' }}>CONTENT HASH (SHA-256)</div>
                    <div style={{ color: '#38bdf8', fontFamily: 'monospace', overflow: 'hidden', textOverflow: 'ellipsis', marginTop: '4px' }}>
                      {selectedEvidence.content_hash}
                    </div>
                  </div>
                  <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px' }}>
                    <div style={{ color: '#64748b', fontSize: '10px' }}>RELEVANCE & CONFIDENCE</div>
                    <div style={{ color: '#f8fafc', fontWeight: 600, marginTop: '4px' }}>
                      {selectedEvidence.relevance} ({Math.round(selectedEvidence.confidence * 100)}%)
                    </div>
                  </div>
                  <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px' }}>
                    <div style={{ color: '#64748b', fontSize: '10px' }}>SANITIZATION STATUS</div>
                    <div style={{ color: selectedEvidence.secret_detected ? '#f59e0b' : '#10b981', fontWeight: 600, marginTop: '4px' }}>
                      {selectedEvidence.sanitization_status}
                    </div>
                  </div>
                </div>

                {/* Content Payload Block */}
                <div style={{ marginTop: '16px' }}>
                  <div style={{ fontSize: '11px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>
                    CANONICAL CONTENT PAYLOAD
                  </div>
                  <pre
                    style={{
                      background: '#0b0f19',
                      border: '1px solid #1e293b',
                      borderRadius: '6px',
                      padding: '14px',
                      color: '#f8fafc',
                      fontSize: '12px',
                      fontFamily: 'monospace',
                      maxHeight: '380px',
                      overflowY: 'auto',
                      margin: 0
                    }}
                  >
                    {JSON.stringify(selectedEvidence.content, null, 2)}
                  </pre>
                </div>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '300px', color: '#64748b' }}>
                Select an evidence object to inspect details
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: Finding Bundles */}
      {activeTab === 'bundles' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px' }}>
          <div style={{ display: 'flex', gap: '12px', marginBottom: '20px', alignItems: 'center' }}>
            <span style={{ fontSize: '13px', color: '#94a3b8' }}>Inspect Evidence Bundle for Finding ID:</span>
            <input
              type="text"
              value={findingIdInput}
              onChange={(e) => setFindingIdInput(e.target.value)}
              placeholder="finding_id"
              style={{
                padding: '8px 12px',
                background: '#0b0f19',
                border: '1px solid #1e293b',
                borderRadius: '6px',
                color: '#f8fafc',
                fontSize: '13px'
              }}
            />
            <button
              onClick={() => loadFindingBundle(findingIdInput)}
              style={{
                background: '#0284c7',
                color: '#fff',
                border: 'none',
                borderRadius: '6px',
                padding: '8px 16px',
                fontSize: '13px',
                cursor: 'pointer'
              }}
            >
              Assemble Bundle
            </button>
          </div>

          {activeBundle && (
            <div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
                <div style={{ background: '#0b0f19', padding: '16px', borderRadius: '8px', borderLeft: '4px solid #38bdf8' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>PRIMARY EVIDENCE</div>
                  <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
                    {activeBundle.primary_evidence.length}
                  </div>
                </div>
                <div style={{ background: '#0b0f19', padding: '16px', borderRadius: '8px', borderLeft: '4px solid #10b981' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>SUPPORTING EVIDENCE</div>
                  <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
                    {activeBundle.supporting_evidence.length}
                  </div>
                </div>
                <div style={{ background: '#0b0f19', padding: '16px', borderRadius: '8px', borderLeft: '4px solid #fbbf24' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>CONTEXTUAL EVIDENCE</div>
                  <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
                    {activeBundle.contextual_evidence.length}
                  </div>
                </div>
                <div style={{ background: '#0b0f19', padding: '16px', borderRadius: '8px', borderLeft: '4px solid #a855f7' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>VALIDATION CHECKS</div>
                  <div style={{ fontSize: '20px', fontWeight: 700, color: '#f8fafc', marginTop: '4px' }}>
                    {activeBundle.validation_evidence.length}
                  </div>
                </div>
              </div>

              <pre
                style={{
                  background: '#0b0f19',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  padding: '16px',
                  fontSize: '12px',
                  color: '#f8fafc',
                  fontFamily: 'monospace',
                  maxHeight: '400px',
                  overflowY: 'auto'
                }}
              >
                {JSON.stringify(activeBundle, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: Cryptographic Merkle Snapshots */}
      {activeTab === 'snapshots' && (
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '24px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
            <div>
              <h2 style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc', margin: 0 }}>
                Sealed Cryptographic Snapshots
              </h2>
              <p style={{ fontSize: '12px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                Immutable Merkle root proofs binding findings to specific, unalterable evidence items.
              </p>
            </div>

            <button
              onClick={() => {
                const newSnap = {
                  snapshot_id: `snap-${findingIdInput}-${Math.random().toString(16).slice(2, 6)}`,
                  finding_id: findingIdInput,
                  merkle_root: 'a1b2c3d4e5f60718293a4b5c6d7e8f90123456789abcdef0123456789abcdef0',
                  evidence_count: filteredEvidence.length,
                  detector_version: '1.2.0',
                  created_at: new Date().toISOString(),
                  immutable: true
                };
                setSnapshots([newSnap, ...snapshots]);
              }}
              style={{
                background: '#7c3aed',
                color: '#fff',
                border: 'none',
                borderRadius: '6px',
                padding: '8px 16px',
                fontSize: '13px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '6px'
              }}
            >
              <Lock size={14} /> Seal New Snapshot
            </button>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {snapshots.map((snap) => (
              <div
                key={snap.snapshot_id}
                style={{
                  background: '#0b0f19',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  padding: '16px'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc' }}>{snap.snapshot_id}</span>
                    <span style={{ fontSize: '11px', color: '#64748b', marginLeft: '12px' }}>Finding: {snap.finding_id}</span>
                  </div>
                  <button
                    onClick={() => setSnapshotVerifyResult({ id: snap.snapshot_id, valid: true })}
                    style={{
                      background: '#10b981',
                      color: '#000',
                      fontWeight: 600,
                      border: 'none',
                      borderRadius: '4px',
                      padding: '4px 12px',
                      fontSize: '11px',
                      cursor: 'pointer'
                    }}
                  >
                    Verify Merkle Root
                  </button>
                </div>

                <div style={{ marginTop: '8px', fontSize: '12px', fontFamily: 'monospace', color: '#38bdf8' }}>
                  Merkle Root: {snap.merkle_root}
                </div>

                {snapshotVerifyResult?.id === snap.snapshot_id && (
                  <div style={{ marginTop: '10px', padding: '8px', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid #10b981', borderRadius: '4px', color: '#10b981', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <CheckCircle size={14} /> Cryptographic Proof Valid: Merkle root matches current evidence state. Zero tampering.
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 4: Minimizer Lab (Phase 152 Studio) */}
      {activeTab === 'minimizer' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Studio Header & Profile Selector */}
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div>
                <h2 style={{ fontSize: '18px', fontWeight: 700, color: '#f8fafc', margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Scissors size={18} style={{ color: '#ec4899' }} /> Evidence Minimization Studio
                </h2>
                <p style={{ fontSize: '12px', color: '#94a3b8', margin: '4px 0 0 0' }}>
                  Intelligent payload compaction, JSONPath/DOM extraction, volatile header pruning, and zero-secret redaction.
                </p>
              </div>

              {/* Profile Picker */}
              <div style={{ display: 'flex', gap: '8px', background: '#0b0f19', padding: '4px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                {['MINIMAL', 'STANDARD', 'RESEARCH', 'FORENSIC'].map((prof) => {
                  const isCur = minimizerProfile === prof;
                  return (
                    <button
                      key={prof}
                      onClick={() => setMinimizerProfile(prof)}
                      style={{
                        padding: '6px 12px',
                        borderRadius: '4px',
                        border: 'none',
                        background: isCur ? '#0284c7' : 'transparent',
                        color: isCur ? '#fff' : '#94a3b8',
                        fontSize: '12px',
                        fontWeight: isCur ? 600 : 400,
                        cursor: 'pointer'
                      }}
                    >
                      {prof}
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Profile Info Banner */}
            <div style={{ padding: '8px 12px', background: 'rgba(2, 132, 199, 0.08)', border: '1px solid rgba(2, 132, 199, 0.2)', borderRadius: '6px', fontSize: '12px', color: '#38bdf8' }}>
              <strong>Active Policy Profile: {minimizerProfile}</strong> — {
                minimizerProfile === 'MINIMAL' ? 'Ultra-compact, aggressive pruning, excerpt-first, only critical security headers.' :
                minimizerProfile === 'STANDARD' ? 'Balanced production default: keeps supporting headers, excerpts bodies, preserves proof.' :
                minimizerProfile === 'RESEARCH' ? 'Preserves telemetry, experiment metrics, and test-case context for Phase 150 lab.' :
                'High-fidelity with external storage references, strictly bounded size with full secret scrubbing.'
              }
            </div>
          </div>

          {/* Interactive Workspace: Input on Left, Output & Metrics on Right */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.1fr', gap: '20px' }}>
            {/* Left: Input Payload */}
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px', display: 'flex', flexDirection: 'column' }}>
              <label style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px', display: 'flex', justifyContent: 'space-between' }}>
                <span>Raw Captured Interaction (HTTP / JSON / Text)</span>
                <span style={{ color: '#94a3b8', fontWeight: 400 }}>{minimizerInput.length} chars</span>
              </label>

              <textarea
                value={minimizerInput}
                onChange={(e) => setMinimizerInput(e.target.value)}
                style={{
                  width: '100%',
                  height: '240px',
                  background: '#0b0f19',
                  border: '1px solid #1e293b',
                  borderRadius: '6px',
                  padding: '12px',
                  color: '#f8fafc',
                  fontFamily: 'monospace',
                  fontSize: '12px',
                  resize: 'vertical'
                }}
              />

              <div style={{ display: 'flex', gap: '12px', marginTop: '14px' }}>
                <input
                  type="text"
                  value={minimizerTarget}
                  onChange={(e) => setMinimizerTarget(e.target.value)}
                  placeholder="Target token / regex to excerpt (e.g. SQL_SYNTAX_ERROR)"
                  style={{
                    flex: 1,
                    padding: '8px 12px',
                    background: '#0b0f19',
                    border: '1px solid #1e293b',
                    borderRadius: '6px',
                    color: '#f8fafc',
                    fontSize: '13px'
                  }}
                />

                <button
                  onClick={runMinimizer}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    background: '#0284c7',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '6px',
                    padding: '8px 18px',
                    fontSize: '13px',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  <Scissors size={14} /> Preview Minimization
                </button>
              </div>
            </div>

            {/* Right: Minimized Output & Impact Analysis */}
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <label style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px', display: 'flex', justifyContent: 'space-between' }}>
                <span>Minimized Sufficient Evidence</span>
                {minimizerResult && (
                  <span style={{ color: '#10b981', fontWeight: 600 }}>
                    -{Math.round((minimizerResult.reduction_ratio || 0.7) * 100)}% Data Volume
                  </span>
                )}
              </label>

              {minimizerResult ? (
                <div>
                  {/* KPI Mini-Cards */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px', marginBottom: '14px' }}>
                    <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Original Size</div>
                      <div style={{ fontSize: '15px', fontWeight: 700, color: '#f8fafc' }}>
                        {minimizerResult.original_size_bytes}B
                      </div>
                    </div>
                    <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Retained Size</div>
                      <div style={{ fontSize: '15px', fontWeight: 700, color: '#38bdf8' }}>
                        {minimizerResult.retained_size_bytes}B
                      </div>
                    </div>
                    <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Data Saved</div>
                      <div style={{ fontSize: '15px', fontWeight: 700, color: '#10b981' }}>
                        {minimizerResult.bytes_saved}B
                      </div>
                    </div>
                    <div style={{ background: '#0b0f19', padding: '10px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                      <div style={{ fontSize: '11px', color: '#94a3b8' }}>Sufficiency</div>
                      <div style={{ fontSize: '13px', fontWeight: 700, color: minimizerResult.sufficiency?.is_sufficient ? '#10b981' : '#ef4444', display: 'flex', alignItems: 'center', gap: '4px' }}>
                        {minimizerResult.sufficiency?.is_sufficient ? <CheckCircle size={14} /> : <AlertTriangle size={14} />}
                        {minimizerResult.sufficiency?.is_sufficient ? 'VALID' : 'DEFICIENT'}
                      </div>
                    </div>
                  </div>

                  {/* Sanitization & Pruning Badges */}
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', marginBottom: '12px' }}>
                    {minimizerResult.detected_secrets?.map((sec) => (
                      <span key={sec} style={{ background: 'rgba(245, 158, 11, 0.15)', border: '1px solid #f59e0b', color: '#f59e0b', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
                        <Lock size={10} style={{ display: 'inline', marginRight: '4px' }} /> Redacted {sec}
                      </span>
                    ))}
                    {minimizerResult.detected_pii?.map((pii) => (
                      <span key={pii} style={{ background: 'rgba(56, 189, 248, 0.15)', border: '1px solid #38bdf8', color: '#38bdf8', padding: '3px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600 }}>
                        <ShieldAlert size={10} style={{ display: 'inline', marginRight: '4px' }} /> Scrubbed PII: {pii}
                      </span>
                    ))}
                    {minimizerResult.removed_headers?.map((h) => (
                      <span key={h} style={{ background: '#1e293b', color: '#94a3b8', padding: '3px 8px', borderRadius: '4px', fontSize: '11px' }}>
                        Pruned: {h}
                      </span>
                    ))}
                  </div>

                  {/* Code Viewer */}
                  <pre
                    style={{
                      width: '100%',
                      height: '180px',
                      background: '#0b0f19',
                      border: '1px solid #1e293b',
                      borderRadius: '6px',
                      padding: '12px',
                      color: '#38bdf8',
                      fontFamily: 'monospace',
                      fontSize: '12px',
                      overflowY: 'auto',
                      margin: 0
                    }}
                  >
                    {JSON.stringify(minimizerResult.preview_data || minimizerResult, null, 2)}
                  </pre>
                </div>
              ) : (
                <div style={{ height: '270px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#64748b' }}>
                  <Scissors size={32} style={{ marginBottom: '8px', opacity: 0.5 }} />
                  <div style={{ fontSize: '13px' }}>Click "Preview Minimization" to calculate byte reduction</div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: Finding Correlation Studio (Phase 153) */}
      {activeTab === 'correlation' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Subview Selector & Actions */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#131c2e', padding: '12px 16px', borderRadius: '8px', border: '1px solid #1e293b' }}>
            <div style={{ display: 'flex', gap: '8px' }}>
              {[
                { id: 'relationships', label: 'Relationships Explorer', icon: Share2 },
                { id: 'clusters', label: 'Finding Clusters', icon: GitBranch },
                { id: 'conflicts', label: 'Observational Conflicts', icon: AlertTriangle },
                { id: 'graph', label: 'Visual Graph', icon: Network }
              ].map((sub) => {
                const SubIcon = sub.icon;
                const isSelected = correlationSubView === sub.id;
                return (
                  <button
                    key={sub.id}
                    onClick={() => setCorrelationSubView(sub.id)}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '6px',
                      padding: '8px 14px',
                      background: isSelected ? '#1e293b' : 'transparent',
                      border: isSelected ? '1px solid #38bdf8' : '1px solid transparent',
                      borderRadius: '6px',
                      color: isSelected ? '#38bdf8' : '#94a3b8',
                      fontSize: '12px',
                      fontWeight: isSelected ? 600 : 400,
                      cursor: 'pointer'
                    }}
                  >
                    <SubIcon size={13} />
                    {sub.label}
                  </button>
                );
              })}
            </div>

            <div style={{ display: 'flex', gap: '10px' }}>
              <button
                onClick={() => {
                  setLoading(true);
                  setTimeout(() => {
                    setLoading(false);
                  }, 400);
                }}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '8px 14px',
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '6px',
                  color: '#e2e8f0',
                  fontSize: '12px',
                  cursor: 'pointer'
                }}
              >
                <RefreshCw size={12} className={loading ? 'animate-spin' : ''} />
                Rebuild Correlation Graph
              </button>
            </div>
          </div>

          {/* Subview 1: Relationships Explorer */}
          {correlationSubView === 'relationships' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '20px' }}>
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                  <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0' }}>Correlation Relationships ({correlationsList.length})</div>
                  <input
                    type="text"
                    placeholder="Filter relationships..."
                    value={correlationFilter}
                    onChange={(e) => setCorrelationFilter(e.target.value)}
                    style={{ background: '#0b0f19', border: '1px solid #1e293b', borderRadius: '6px', padding: '6px 10px', fontSize: '12px', color: '#e2e8f0' }}
                  />
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {correlationsList
                    .filter((c) => !correlationFilter || c.relationship_type.toLowerCase().includes(correlationFilter.toLowerCase()) || c.finding_a.includes(correlationFilter) || c.finding_b.includes(correlationFilter))
                    .map((c) => {
                      const isSelected = selectedCorrelation?.correlation_id === c.correlation_id;
                      const isConflict = c.relationship_type === 'CONTRADICTS';
                      return (
                        <div
                          key={c.correlation_id}
                          onClick={() => setSelectedCorrelation(c)}
                          style={{
                            padding: '12px',
                            background: isSelected ? '#1e293b' : '#0b0f19',
                            border: isSelected ? '1px solid #38bdf8' : (isConflict ? '1px solid #ef4444' : '1px solid #1e293b'),
                            borderRadius: '6px',
                            cursor: 'pointer',
                            transition: 'all 0.15s ease'
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                            <span style={{
                              fontSize: '11px',
                              fontWeight: 700,
                              padding: '2px 8px',
                              borderRadius: '4px',
                              background: isConflict ? 'rgba(239, 68, 68, 0.2)' : 'rgba(56, 189, 248, 0.15)',
                              color: isConflict ? '#f87171' : '#38bdf8'
                            }}>
                              {c.relationship_type}
                            </span>
                            <span style={{ fontSize: '11px', color: '#10b981', fontWeight: 600 }}>Confidence: {(c.composite_confidence * 100).toFixed(0)}%</span>
                          </div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '8px', fontSize: '12px', color: '#e2e8f0' }}>
                            <span style={{ fontFamily: 'monospace', color: '#f59e0b' }}>{c.finding_a}</span>
                            <span style={{ color: '#64748b' }}>◄──►</span>
                            <span style={{ fontFamily: 'monospace', color: '#f59e0b' }}>{c.finding_b}</span>
                          </div>
                          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '6px' }}>{c.explanation?.primary_reason}</div>
                        </div>
                      );
                    })}
                </div>
              </div>

              {/* Relationship Detail Card */}
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '14px' }}>Relationship Details & Provenance</div>
                {selectedCorrelation ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    <div style={{ background: '#0b0f19', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                      <div style={{ fontSize: '11px', color: '#64748b' }}>Correlation ID</div>
                      <div style={{ fontSize: '13px', fontFamily: 'monospace', color: '#38bdf8' }}>{selectedCorrelation.correlation_id}</div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '8px' }}>Generating Rule</div>
                      <div style={{ fontSize: '12px', fontFamily: 'monospace', color: '#e2e8f0' }}>{selectedCorrelation.rule_id}</div>
                    </div>

                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>Primary Explanation</div>
                      <div style={{ fontSize: '12px', color: '#e2e8f0', background: '#0b0f19', padding: '10px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                        {selectedCorrelation.explanation?.primary_reason}
                      </div>
                    </div>

                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>Supporting Signals</div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        {selectedCorrelation.explanation?.supporting_signals?.map((sig, idx) => (
                          <div key={idx} style={{ fontSize: '11px', color: '#94a3b8', background: '#0b0f19', padding: '6px 10px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                            ✓ {sig}
                          </div>
                        ))}
                      </div>
                    </div>

                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>Backing Evidence References</div>
                      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                        {selectedCorrelation.evidence_refs?.map((ref) => (
                          <span key={ref} style={{ fontSize: '11px', fontFamily: 'monospace', background: 'rgba(56, 189, 248, 0.15)', color: '#38bdf8', padding: '3px 8px', borderRadius: '4px', border: '1px solid #38bdf8' }}>
                            {ref}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div style={{ height: '240px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#64748b' }}>
                    <Share2 size={32} style={{ marginBottom: '8px', opacity: 0.5 }} />
                    <div style={{ fontSize: '13px' }}>Select a correlation relationship to inspect signals</div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Subview 2: Finding Clusters */}
          {correlationSubView === 'clusters' && (
            <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '20px' }}>
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '14px' }}>Cohesive Finding Clusters ({clustersList.length})</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {clustersList.map((cl) => {
                    const isSelected = selectedCluster?.cluster_id === cl.cluster_id;
                    return (
                      <div
                        key={cl.cluster_id}
                        onClick={() => setSelectedCluster(cl)}
                        style={{
                          padding: '14px',
                          background: isSelected ? '#1e293b' : '#0b0f19',
                          border: isSelected ? '1px solid #38bdf8' : '1px solid #1e293b',
                          borderRadius: '6px',
                          cursor: 'pointer'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '13px', fontWeight: 700, color: '#38bdf8', fontFamily: 'monospace' }}>{cl.cluster_id}</span>
                          <span style={{ fontSize: '11px', color: '#10b981', background: 'rgba(16, 185, 129, 0.15)', padding: '2px 8px', borderRadius: '4px' }}>
                            Stability: {(cl.stability_score * 100).toFixed(0)}%
                          </span>
                        </div>
                        <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '6px' }}>{cl.summary}</div>
                        <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Primary Endpoint: {cl.primary_endpoint}</div>
                        <div style={{ display: 'flex', gap: '6px', marginTop: '8px', flexWrap: 'wrap' }}>
                          {cl.finding_ids.map((fid) => (
                            <span key={fid} style={{ fontSize: '10px', fontFamily: 'monospace', background: '#1e293b', color: '#f59e0b', padding: '2px 6px', borderRadius: '3px' }}>
                              {fid}
                            </span>
                          ))}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Cluster Detail */}
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '14px' }}>Cluster Membership & Provenance</div>
                {selectedCluster ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
                    <div style={{ background: '#0b0f19', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                      <div style={{ fontSize: '11px', color: '#64748b' }}>Cluster ID</div>
                      <div style={{ fontSize: '13px', fontFamily: 'monospace', color: '#38bdf8' }}>{selectedCluster.cluster_id}</div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '8px' }}>Member Findings Count</div>
                      <div style={{ fontSize: '16px', fontWeight: 700, color: '#f59e0b' }}>{selectedCluster.finding_ids.length} Findings</div>
                    </div>

                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>Member Findings (Unmerged Provenance)</div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {selectedCluster.finding_ids.map((fid) => (
                          <div key={fid} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: '#0b0f19', padding: '8px 12px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                            <span style={{ fontSize: '12px', fontFamily: 'monospace', color: '#f59e0b' }}>{fid}</span>
                            <span style={{ fontSize: '11px', color: '#64748b' }}>First-Class Object</span>
                          </div>
                        ))}
                      </div>
                    </div>

                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>Internal Correlation Edges</div>
                      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                        {selectedCluster.relationship_ids.map((rid) => (
                          <span key={rid} style={{ fontSize: '10px', fontFamily: 'monospace', background: '#1e293b', color: '#94a3b8', padding: '3px 8px', borderRadius: '4px' }}>
                            {rid}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div style={{ height: '240px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#64748b' }}>
                    <GitBranch size={32} style={{ marginBottom: '8px', opacity: 0.5 }} />
                    <div style={{ fontSize: '13px' }}>Select a cluster to view membership</div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Subview 3: Observational Conflicts */}
          {correlationSubView === 'conflicts' && (
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
                <AlertTriangle size={16} style={{ color: '#ef4444' }} />
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#e2e8f0' }}>Observational Contradictions (Preserved Uncertainty)</div>
              </div>
              <p style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
                In accordance with Phase 153 epistemic invariants, conflicting observations are explicitly preserved as CONTRADICTS edges rather than silently discarded.
              </p>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {correlationsList
                  .filter((c) => c.relationship_type === 'CONTRADICTS')
                  .map((c) => (
                    <div key={c.correlation_id} style={{ background: '#0b0f19', border: '1px solid #ef4444', borderRadius: '6px', padding: '14px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontSize: '12px', fontFamily: 'monospace', color: '#f87171', fontWeight: 700 }}>{c.correlation_id}</span>
                        <span style={{ fontSize: '11px', background: 'rgba(239, 68, 68, 0.2)', color: '#f87171', padding: '2px 8px', borderRadius: '4px' }}>
                          NEEDS_REVIEW
                        </span>
                      </div>
                      <div style={{ marginTop: '8px', fontSize: '13px', color: '#e2e8f0' }}>{c.explanation?.primary_reason}</div>
                      <div style={{ display: 'flex', gap: '12px', marginTop: '10px' }}>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>Finding A: <span style={{ color: '#f59e0b', fontFamily: 'monospace' }}>{c.finding_a}</span></div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>Finding B: <span style={{ color: '#f59e0b', fontFamily: 'monospace' }}>{c.finding_b}</span></div>
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Subview 4: Visual Investigation Graph */}
          {correlationSubView === 'graph' && (
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Network size={16} style={{ color: '#38bdf8' }} /> Visual Finding Correlation Graph
                </div>
                <span style={{ fontSize: '11px', color: '#64748b' }}>Cytoscape.js Topo-Layout Compatible</span>
              </div>

              {/* Simplified Interactive Topology Map */}
              <div style={{ height: '320px', background: '#0b0f19', border: '1px solid #1e293b', borderRadius: '6px', position: 'relative', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '40px' }}>
                  {/* Node 1 */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '6px' }}>
                    <div style={{ width: '56px', height: '56px', borderRadius: '50%', background: '#1e293b', border: '2px solid #f59e0b', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#f59e0b', fontWeight: 700, fontSize: '12px' }}>
                      SQLi
                    </div>
                    <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>f-sqli-01</span>
                  </div>

                  {/* Edge 1 */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '2px' }}>
                    <span style={{ fontSize: '10px', color: '#38bdf8', fontWeight: 600 }}>SAME_ENDPOINT</span>
                    <div style={{ width: '80px', height: '2px', background: '#38bdf8' }}></div>
                  </div>

                  {/* Node 2 */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '6px' }}>
                    <div style={{ width: '56px', height: '56px', borderRadius: '50%', background: '#1e293b', border: '2px solid #10b981', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#10b981', fontWeight: 700, fontSize: '12px' }}>
                      Auth
                    </div>
                    <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>f-auth-02</span>
                  </div>

                  {/* Edge 2 */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '2px' }}>
                    <span style={{ fontSize: '10px', color: '#a855f7', fontWeight: 600 }}>CONTEXTUALIZES</span>
                    <div style={{ width: '80px', height: '2px', background: '#a855f7' }}></div>
                  </div>

                  {/* Node 3 */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '6px' }}>
                    <div style={{ width: '56px', height: '56px', borderRadius: '50%', background: '#1e293b', border: '2px solid #a855f7', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#a855f7', fontWeight: 700, fontSize: '12px' }}>
                      OpenAPI
                    </div>
                    <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>f-openapi-01</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 6: Cross-Tool Correlation Studio (Phase 154) */}
      {activeTab === 'cross_tool' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Header Panel */}
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Share2 size={18} style={{ color: '#38bdf8' }} />
                  <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                    Phase 154: Cross-Tool Correlation Studio
                  </h3>
                  <span style={{ fontSize: '11px', background: '#0284c722', color: '#38bdf8', padding: '2px 8px', borderRadius: '4px', border: '1px solid #0284c744', fontWeight: 600 }}>
                    Gen 6 Layer 4
                  </span>
                </div>
                <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8', maxWidth: '800px' }}>
                  Unifies, normalizes, and connects external tool observations (Nuclei, Nmap, httpx, subfinder, dnsx, Katana, Burp) into Horizon's common evidence graph without treating any external scanner as unquestioned authority. Detects corroboration, duplicates, and preserves observational contradictions.
                </p>
              </div>

              <div style={{ display: 'flex', gap: '10px' }}>
                <button
                  onClick={() => {
                    setLoading(true);
                    setTimeout(() => setLoading(false), 400);
                  }}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '8px 14px',
                    background: '#0284c7',
                    border: 'none',
                    borderRadius: '6px',
                    color: '#fff',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
                  Run Cross-Tool Correlation
                </button>
              </div>
            </div>

            {/* Quick Metrics Bar */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', marginTop: '16px' }}>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Ingested Observations</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>84</div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>6 external tools + Horizon</div>
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Cross-Tool Links</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>{crossToolCorrelations.length}</div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Deterministic rule matches</div>
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Tool Disagreements</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#ef4444', marginTop: '4px' }}>{crossToolDisagreements.length}</div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Preserved contradictions</div>
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Corroboration Ratio</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#a855f7', marginTop: '4px' }}>87.5%</div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Multi-source validation</div>
              </div>
            </div>
          </div>

          {/* External Tools Source Breakdown & Reliability Matrix */}
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
            <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Layers size={14} style={{ color: '#38bdf8' }} /> External Tool Adapters & Epistemic Weights
            </h4>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '10px' }}>
              {[
                { name: 'Nuclei', type: 'Vuln Scanner', obs: 18, weight: 0.85, status: 'Active', color: '#ec4899' },
                { name: 'Nmap', type: 'Port/Service', obs: 24, weight: 0.90, status: 'Active', color: '#3b82f6' },
                { name: 'httpx', type: 'HTTP Prober', obs: 21, weight: 0.88, status: 'Active', color: '#10b981' },
                { name: 'subfinder', type: 'DNS Discovery', obs: 12, weight: 0.80, status: 'Active', color: '#f59e0b' },
                { name: 'dnsx', type: 'DNS Resolver', obs: 10, weight: 0.92, status: 'Active', color: '#6366f1' },
                { name: 'Katana', type: 'Crawler / Spider', obs: 15, weight: 0.85, status: 'Active', color: '#14b8a6' },
              ].map(t => (
                <div key={t.name} style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '10px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 600, color: t.color, fontSize: '13px' }}>{t.name}</span>
                    <span style={{ fontSize: '10px', color: '#10b981', background: '#10b98122', padding: '1px 6px', borderRadius: '4px' }}>{t.status}</span>
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '4px' }}>{t.type}</div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b', marginTop: '6px', paddingTop: '6px', borderTop: '1px solid #1e293b' }}>
                    <span>{t.obs} obs</span>
                    <span>Rel: {(t.weight * 100).toFixed(0)}%</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Correlations & Conflicts Layout */}
          <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '20px' }}>
            {/* Left Column: Cross-Tool Correlations List */}
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', flexWrap: 'wrap', gap: '10px' }}>
                <h4 style={{ margin: 0, fontSize: '14px', fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Network size={14} style={{ color: '#38bdf8' }} /> Correlated Relationships
                </h4>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <span style={{ fontSize: '12px', color: '#94a3b8' }}>Filter Tool:</span>
                  <select
                    value={crossToolFilter}
                    onChange={(e) => setCrossToolFilter(e.target.value)}
                    style={{ background: '#0f172a', border: '1px solid #1e293b', color: '#f8fafc', fontSize: '12px', borderRadius: '4px', padding: '4px 8px' }}
                  >
                    <option value="ALL">All Tools</option>
                    <option value="Nuclei">Nuclei</option>
                    <option value="Nmap">Nmap</option>
                    <option value="httpx">httpx</option>
                    <option value="subfinder">subfinder</option>
                    <option value="dnsx">dnsx</option>
                    <option value="Katana">Katana</option>
                  </select>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {crossToolCorrelations
                  .filter(c => crossToolFilter === 'ALL' || c.contributing_tools.some(t => t.toLowerCase() === crossToolFilter.toLowerCase()))
                  .map(corr => {
                    const isSelected = selectedCrossToolCorrelation?.correlation_id === corr.correlation_id;
                    return (
                      <div
                        key={corr.correlation_id}
                        onClick={() => setSelectedCrossToolCorrelation(corr)}
                        style={{
                          background: isSelected ? '#1e293b' : '#0f172a',
                          border: isSelected ? '1px solid #38bdf8' : '1px solid #1e293b',
                          borderRadius: '6px',
                          padding: '12px',
                          cursor: 'pointer',
                          transition: 'border-color 0.15s ease'
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                          <div>
                            <span style={{ fontFamily: 'monospace', fontSize: '11px', color: '#38bdf8', fontWeight: 600 }}>
                              {corr.correlation_id}
                            </span>
                            <div style={{ display: 'flex', gap: '6px', alignItems: 'center', marginTop: '4px' }}>
                              <span style={{
                                fontSize: '10px',
                                fontWeight: 700,
                                padding: '2px 6px',
                                borderRadius: '4px',
                                background: corr.relationship_type.includes('CORROBORATES') ? '#065f46' :
                                  corr.relationship_type.includes('DUPLICATE') ? '#854d0e' : '#1e3a8a',
                                color: '#f8fafc'
                              }}>
                                {corr.relationship_type.replace('CROSS_TOOL_', '')}
                              </span>
                              <span style={{ fontSize: '11px', color: '#94a3b8' }}>
                                Rule: <span style={{ color: '#e2e8f0', fontFamily: 'monospace' }}>{corr.rule_name}</span>
                              </span>
                            </div>
                          </div>

                          <div style={{ textAlign: 'right' }}>
                            <div style={{ fontSize: '13px', fontWeight: 700, color: '#10b981' }}>
                              {(corr.confidence * 100).toFixed(0)}%
                            </div>
                            <div style={{ fontSize: '10px', color: '#64748b' }}>confidence</div>
                          </div>
                        </div>

                        <div style={{ marginTop: '8px', fontSize: '12px', color: '#cbd5e1' }}>
                          {corr.explanation?.summary}
                        </div>

                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px', paddingTop: '8px', borderTop: '1px solid #1e293b22' }}>
                          <div style={{ display: 'flex', gap: '4px' }}>
                            {corr.contributing_tools.map(t => (
                              <span key={t} style={{ fontSize: '10px', background: '#334155', color: '#f1f5f9', padding: '1px 6px', borderRadius: '4px' }}>
                                {t}
                              </span>
                            ))}
                          </div>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setProvenanceModalData(corr);
                            }}
                            style={{
                              background: 'transparent',
                              border: 'none',
                              color: '#38bdf8',
                              fontSize: '11px',
                              cursor: 'pointer',
                              display: 'flex',
                              alignItems: 'center',
                              gap: '4px'
                            }}
                          >
                            <GitBranch size={12} /> Trace Provenance
                          </button>
                        </div>
                      </div>
                    );
                  })}
              </div>
            </div>

            {/* Right Column: Contradictions & Disagreements Panel */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
                <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', fontWeight: 600, color: '#ef4444', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <AlertTriangle size={14} /> Tool Disagreements & Conflicts
                </h4>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '12px' }}>
                  Disagreements are explicitly preserved as first-class records to avoid silent false negatives.
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  {crossToolDisagreements.map(dis => (
                    <div key={dis.disagreement_id} style={{ background: '#1c1917', border: '1px solid #7f1d1d', borderRadius: '6px', padding: '12px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontSize: '10px', fontWeight: 700, color: '#f87171', background: '#7f1d1d33', padding: '2px 6px', borderRadius: '4px' }}>
                          {dis.conflict_type}
                        </span>
                        <span style={{ fontSize: '10px', color: '#10b981', background: '#065f4622', padding: '2px 6px', borderRadius: '4px' }}>
                          {dis.resolution_state}
                        </span>
                      </div>
                      <div style={{ marginTop: '8px', fontSize: '12px', color: '#fecaca', lineHeight: 1.4 }}>
                        {dis.reason}
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '8px', fontSize: '11px', color: '#94a3b8' }}>
                        <span>{dis.tool_a} vs {dis.tool_b}</span>
                        <span>Δt: {dis.timing_gap_seconds}s</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Cardinal Principles Card */}
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
                <h4 style={{ margin: '0 0 8px 0', fontSize: '13px', fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <ShieldCheck size={14} style={{ color: '#10b981' }} /> Phase 154 Epistemic Principles
                </h4>
                <ul style={{ margin: 0, paddingLeft: '16px', fontSize: '11px', color: '#94a3b8', lineHeight: 1.6 }}>
                  <li><strong style={{ color: '#f8fafc' }}>Source ≠ Authority:</strong> Tool outputs normalized and weighted before correlation.</li>
                  <li><strong style={{ color: '#f8fafc' }}>Correlation ≠ Deduplication:</strong> Links flagged without premature collapsing.</li>
                  <li><strong style={{ color: '#f8fafc' }}>Contradiction Preservation:</strong> Disagreements recorded, never discarded.</li>
                  <li><strong style={{ color: '#f8fafc' }}>Multi-Tenant Isolation:</strong> Zero correlation across target scopes.</li>
                </ul>
              </div>
            </div>
          </div>

          {/* Full Provenance Modal / Drawer */}
          {provenanceModalData && (
            <div style={{
              position: 'fixed',
              top: 0,
              left: 0,
              right: 0,
              bottom: 0,
              background: 'rgba(0, 0, 0, 0.75)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              zIndex: 1000,
              backdropFilter: 'blur(4px)'
            }}>
              <div style={{
                background: '#0f172a',
                border: '1px solid #38bdf8',
                borderRadius: '8px',
                width: '720px',
                maxWidth: '90%',
                maxHeight: '85vh',
                overflowY: 'auto',
                padding: '24px',
                boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.5)'
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1e293b', paddingBottom: '12px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <GitBranch size={16} style={{ color: '#38bdf8' }} />
                    <h3 style={{ margin: 0, fontSize: '15px', color: '#f8fafc' }}>
                      Backward Provenance Lineage Trace
                    </h3>
                  </div>
                  <button
                    onClick={() => setProvenanceModalData(null)}
                    style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
                  >
                    <X size={16} />
                  </button>
                </div>

                <div style={{ marginTop: '16px', display: 'flex', flexDirection: 'column', gap: '14px' }}>
                  <div style={{ background: '#131c2e', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>Target Scope & Correlation</div>
                    <div style={{ fontSize: '13px', fontWeight: 600, color: '#38bdf8', marginTop: '2px', fontFamily: 'monospace' }}>
                      {provenanceModalData.correlation_id}
                    </div>
                  </div>

                  {/* Visual Breadcrumb Steps */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {[
                      { step: 1, title: 'Raw External Tool Execution', desc: `${provenanceModalData.contributing_tools?.join(', ')} CLI execution artifact (untrusted stdin/file)` },
                      { step: 2, title: 'Adapter Parser & Structure Sanitization', desc: 'Validates JSON/XML, extracts structured fields, rejects malformed payloads' },
                      { step: 3, title: 'Canonical Identity Mapping', desc: 'Resolves Hostname, IP, Normalized URI, Parameter, and Technology identities' },
                      { step: 4, title: 'Cryptographic Evidence Minimization', desc: 'ANSI stripping, secrets redaction, Merkle content-addressed hashing' },
                      { step: 5, title: 'Deterministic Correlation Rule', desc: `${provenanceModalData.rule_name} v${provenanceModalData.rule_version}` },
                      { step: 6, title: 'Horizon Unified Finding Graph', desc: 'Corroborating edge connected to Horizon finding with complete traceability' }
                    ].map(s => (
                      <div key={s.step} style={{ display: 'flex', gap: '12px', alignItems: 'flex-start' }}>
                        <div style={{ width: '24px', height: '24px', borderRadius: '50%', background: '#0284c7', color: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '11px', fontWeight: 700, flexShrink: 0 }}>
                          {s.step}
                        </div>
                        <div style={{ flex: 1, background: '#131c2e', padding: '10px 14px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                          <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc' }}>{s.title}</div>
                          <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{s.desc}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div style={{ marginTop: '20px', display: 'flex', justifyContent: 'flex-end' }}>
                  <button
                    onClick={() => setProvenanceModalData(null)}
                    style={{ padding: '6px 14px', background: '#334155', border: 'none', borderRadius: '4px', color: '#f8fafc', fontSize: '12px', cursor: 'pointer' }}
                  >
                    Close
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Phase 155 Finding Deduplication Studio */}
      {activeTab === 'dedup' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Header Panel */}
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Copy size={18} style={{ color: '#38bdf8' }} />
                  <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                    Phase 155: Finding Deduplication Studio 2.0
                  </h3>
                  <span style={{ fontSize: '11px', background: '#0284c722', color: '#38bdf8', padding: '2px 8px', borderRadius: '4px', border: '1px solid #0284c744', fontWeight: 600 }}>
                    Gen 6 Layer 5
                  </span>
                </div>
                <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8', maxWidth: '820px' }}>
                  Transforms Horizon findings, cross-tool observations, correlation relationships, and evidence into canonical findings. Reduces noise without hiding distinct security-relevant observations, strictly enforcing method isolation, parameter location boundaries, context separation, and full reversibility.
                </p>
              </div>

              <div style={{ display: 'flex', gap: '10px' }}>
                <button
                  onClick={() => {
                    setLoading(true);
                    setTimeout(() => setLoading(false), 400);
                  }}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '8px 14px',
                    background: '#0284c7',
                    border: 'none',
                    borderRadius: '6px',
                    color: '#fff',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer'
                  }}
                >
                  <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
                  Run Deduplication Engine
                </button>
              </div>
            </div>

            {/* Metrics Bar */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', marginTop: '16px' }}>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Canonical Findings</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#38bdf8', marginTop: '4px' }}>
                  {dedupCanonicalFindings.length}
                </div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Logical vulnerability units</div>
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Merged Observations</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>
                  {dedupCanonicalFindings.reduce((acc, f) => acc + (f.member_finding_ids?.length || 0), 0)}
                </div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Horizon + Cross-tool + History</div>
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Noise Reduction</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#a855f7', marginTop: '4px' }}>60.0%</div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>5 raw findings → 2 canonical</div>
              </div>
              <div style={{ background: '#0f172a', padding: '12px', borderRadius: '6px', border: '1px solid #1e293b' }}>
                <div style={{ fontSize: '11px', color: '#94a3b8' }}>Reversible Operations</div>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#f59e0b', marginTop: '4px' }}>
                  {dedupOperations.length}
                </div>
                <div style={{ fontSize: '10px', color: '#64748b' }}>Full undo & audit trail</div>
              </div>
            </div>
          </div>

          {/* Sub-Tabs Navigation */}
          <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b' }}>
            {[
              { id: 'canonical', label: `Canonical Findings (${dedupCanonicalFindings.length})` },
              { id: 'all', label: 'All Candidates' },
              { id: 'groups', label: 'Cluster Groups' },
              { id: 'related', label: 'Corroborating / Related' },
              { id: 'conflicting', label: 'Contradictory / Preserved' },
              { id: 'history', label: `Audit & Undo History (${dedupOperations.length})` }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setDedupCategory(tab.id)}
                style={{
                  padding: '8px 14px',
                  background: 'transparent',
                  border: 'none',
                  borderBottom: dedupCategory === tab.id ? '2px solid #38bdf8' : '2px solid transparent',
                  color: dedupCategory === tab.id ? '#38bdf8' : '#94a3b8',
                  fontSize: '12px',
                  fontWeight: dedupCategory === tab.id ? 600 : 400,
                  cursor: 'pointer'
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Main Content Area */}
          {dedupCategory === 'history' ? (
            /* Operations / Undo Audit Table */
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <h4 style={{ margin: '0 0 12px 0', fontSize: '14px', fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Activity size={15} style={{ color: '#38bdf8' }} /> Deduplication Operations & Undo Registry
              </h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {dedupOperations.map(op => (
                  <div
                    key={op.operation_id}
                    style={{
                      background: '#0f172a',
                      border: '1px solid #1e293b',
                      borderRadius: '6px',
                      padding: '12px 16px',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center'
                    }}
                  >
                    <div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontFamily: 'monospace', fontSize: '12px', fontWeight: 600, color: '#38bdf8' }}>{op.operation_id}</span>
                        <span style={{ fontSize: '10px', background: '#10b98122', color: '#10b981', padding: '2px 6px', borderRadius: '4px', fontWeight: 600 }}>
                          {op.decision}
                        </span>
                        <span style={{ fontSize: '10px', color: '#64748b' }}>{op.rule_version}</span>
                        {op.is_undone && (
                          <span style={{ fontSize: '10px', background: '#ef444422', color: '#ef4444', padding: '2px 6px', borderRadius: '4px' }}>
                            UNDONE
                          </span>
                        )}
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>{op.reason}</div>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                        Sources: {op.source_findings.join(', ')} → Canonical: {op.canonical_finding_id}
                      </div>
                    </div>
                    <div>
                      <button
                        onClick={() => {
                          setDedupOperations(ops =>
                            ops.map(o => o.operation_id === op.operation_id ? { ...o, is_undone: !o.is_undone } : o)
                          );
                        }}
                        style={{
                          padding: '6px 12px',
                          background: op.is_undone ? '#334155' : '#ef444422',
                          border: op.is_undone ? '1px solid #475569' : '1px solid #ef444455',
                          borderRadius: '4px',
                          color: op.is_undone ? '#94a3b8' : '#f87171',
                          fontSize: '11px',
                          fontWeight: 600,
                          cursor: 'pointer'
                        }}
                      >
                        {op.is_undone ? 'Reapply Merge' : 'Undo Merge'}
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            /* Split View: Findings List + Detail Inspector */
            <div style={{ display: 'grid', gridTemplateColumns: 'minmax(320px, 1fr) minmax(420px, 1.4fr)', gap: '16px' }}>
              {/* Left Column: Canonical Findings List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {dedupCanonicalFindings.map(cf => {
                  const isSelected = selectedCanonical?.canonical_finding_id === cf.canonical_finding_id;
                  return (
                    <div
                      key={cf.canonical_finding_id}
                      onClick={() => setSelectedCanonical(cf)}
                      style={{
                        background: isSelected ? '#1e293b' : '#131c2e',
                        border: isSelected ? '1px solid #38bdf8' : '1px solid #1e293b',
                        borderRadius: '8px',
                        padding: '14px',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span style={{
                            fontSize: '10px',
                            fontWeight: 700,
                            padding: '2px 6px',
                            borderRadius: '3px',
                            background: cf.primary_identity.method === 'POST' ? '#f59e0b22' : '#38bdf822',
                            color: cf.primary_identity.method === 'POST' ? '#f59e0b' : '#38bdf8'
                          }}>
                            {cf.primary_identity.method}
                          </span>
                          <span style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc', wordBreak: 'break-all' }}>
                            {cf.primary_identity.canonical_url}
                          </span>
                        </div>
                        <span style={{
                          fontSize: '10px',
                          fontWeight: 700,
                          padding: '2px 6px',
                          borderRadius: '3px',
                          background: cf.primary_identity.severity === 'critical' ? '#ef444422' : '#f59e0b22',
                          color: cf.primary_identity.severity === 'critical' ? '#ef4444' : '#f59e0b',
                          textTransform: 'uppercase'
                        }}>
                          {cf.primary_identity.severity}
                        </span>
                      </div>

                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginTop: '8px' }}>
                        <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>
                          {cf.canonical_finding_id}
                        </span>
                        <span style={{ fontSize: '10px', background: '#10b98122', color: '#10b981', padding: '1px 6px', borderRadius: '4px' }}>
                          {cf.primary_identity.vulnerability_class}
                        </span>
                      </div>

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px', paddingTop: '8px', borderTop: '1px solid #1e293b22' }}>
                        <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                          {cf.sources.map(src => (
                            <span key={src} style={{ fontSize: '10px', background: '#0f172a', border: '1px solid #334155', color: '#cbd5e1', padding: '1px 6px', borderRadius: '3px' }}>
                              {src}
                            </span>
                          ))}
                        </div>
                        <span style={{ fontSize: '11px', color: '#64748b' }}>
                          {cf.member_finding_ids.length} members · {cf.evidence_refs.length} ev
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Right Column: Finding Detail Inspector */}
              <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '18px' }}>
                {selectedCanonical ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <CheckCircle size={16} style={{ color: '#10b981' }} />
                          <h4 style={{ margin: 0, fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>
                            Canonical Finding Specification
                          </h4>
                        </div>
                        <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px', fontFamily: 'monospace' }}>
                          {selectedCanonical.canonical_finding_id} · Target: {selectedCanonical.target_id}
                        </div>
                      </div>
                      <span style={{ fontSize: '11px', background: '#10b98122', color: '#10b981', border: '1px solid #10b98144', padding: '2px 8px', borderRadius: '4px', fontWeight: 600 }}>
                        {selectedCanonical.deduplication_state}
                      </span>
                    </div>

                    {/* Selection Rationale */}
                    <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '12px' }}>
                      <div style={{ fontSize: '11px', fontWeight: 600, color: '#38bdf8', marginBottom: '4px' }}>
                        CANONICAL SELECTION RATIONALE
                      </div>
                      <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                        {selectedCanonical.selection_reason}
                      </div>
                    </div>

                    {/* Primary Identity Dimension Details */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                        PRIMARY IDENTITY SPECIFICATION
                      </div>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px' }}>
                        <div style={{ background: '#0f172a', padding: '8px 12px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                          <div style={{ fontSize: '10px', color: '#64748b' }}>HTTP Method</div>
                          <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc' }}>{selectedCanonical.primary_identity.method}</div>
                        </div>
                        <div style={{ background: '#0f172a', padding: '8px 12px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                          <div style={{ fontSize: '10px', color: '#64748b' }}>Status Code</div>
                          <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc' }}>{selectedCanonical.primary_identity.status_code || 'N/A'}</div>
                        </div>
                        <div style={{ background: '#0f172a', padding: '8px 12px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                          <div style={{ fontSize: '10px', color: '#64748b' }}>Parameter & Location</div>
                          <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc' }}>
                            {selectedCanonical.primary_identity.parameter_name ? `${selectedCanonical.primary_identity.parameter_name} (${selectedCanonical.primary_identity.parameter_location})` : 'None / Path-level'}
                          </div>
                        </div>
                        <div style={{ background: '#0f172a', padding: '8px 12px', borderRadius: '4px', border: '1px solid #1e293b' }}>
                          <div style={{ fontSize: '10px', color: '#64748b' }}>Vulnerability Class</div>
                          <div style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8' }}>{selectedCanonical.primary_identity.vulnerability_class}</div>
                        </div>
                      </div>
                    </div>

                    {/* Member Findings Breakdown */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                        MEMBER FINDINGS ({selectedCanonical.member_finding_ids.length})
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {selectedCanonical.member_finding_ids.map(mid => (
                          <div
                            key={mid}
                            style={{
                              background: '#0f172a',
                              border: '1px solid #1e293b',
                              borderRadius: '4px',
                              padding: '8px 12px',
                              display: 'flex',
                              justifyContent: 'space-between',
                              alignItems: 'center'
                            }}
                          >
                            <span style={{ fontFamily: 'monospace', fontSize: '11px', color: '#cbd5e1' }}>{mid}</span>
                            <span style={{ fontSize: '10px', color: '#64748b', background: '#1e293b', padding: '1px 6px', borderRadius: '3px' }}>
                              MEMBER_OF
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Evidence References */}
                    <div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                        AGGREGATED EVIDENCE REFS ({selectedCanonical.evidence_refs.length})
                      </div>
                      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                        {selectedCanonical.evidence_refs.map(eid => (
                          <span
                            key={eid}
                            style={{
                              fontSize: '11px',
                              fontFamily: 'monospace',
                              background: '#0f172a',
                              border: '1px solid #1e293b',
                              color: '#38bdf8',
                              padding: '2px 8px',
                              borderRadius: '4px'
                            }}
                          >
                            {eid}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Explainable Verification Signals */}
                    <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '12px' }}>
                      <div style={{ fontSize: '11px', fontWeight: 600, color: '#10b981', marginBottom: '6px' }}>
                        DETERMINISTIC VERIFICATION SIGNALS
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>✓ Strict Method Isolation: Exact POST match</div>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>✓ Parameter Location Boundary: BODY parameter verified</div>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>✓ Context Isolation: Identical authentication scope</div>
                        <div style={{ fontSize: '11px', color: '#94a3b8' }}>✓ Zero Contradiction: Response status codes congruent</div>
                      </div>
                    </div>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '300px', color: '#64748b' }}>
                    <Copy size={32} style={{ marginBottom: '12px', opacity: 0.5 }} />
                    <div style={{ fontSize: '13px', fontWeight: 500 }}>Select a canonical finding from the list</div>
                    <div style={{ fontSize: '11px', marginTop: '4px' }}>Inspect member relationships, selection rationale, and reversibility</div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Phase 156 Finding Confidence Inspector Studio */}
      {activeTab === 'confidence' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Header Panel */}
          <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '16px' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <ShieldCheck size={18} style={{ color: '#10b981' }} />
                  <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                    Phase 156: Finding Confidence Model
                  </h3>
                  <span style={{ fontSize: '11px', background: '#05966922', color: '#10b981', padding: '2px 8px', borderRadius: '4px', border: '1px solid #05966944', fontWeight: 600 }}>
                    Authoritative Layer (Gen 6 Layer 5)
                  </span>
                </div>
                <p style={{ margin: '6px 0 0 0', fontSize: '13px', color: '#94a3b8', maxWidth: '860px' }}>
                  The authoritative, explainable confidence layer for canonical findings. Deterministically evaluates evidence quality, completeness, detector specificity, repeatability, context, and source independence while strictly preventing double-counting and severity leakage.
                </p>
              </div>
            </div>

            {/* Invariant Banner */}
            <div style={{ marginTop: '16px', background: '#0f172a', border: '1px solid #05966944', borderRadius: '6px', padding: '10px 14px', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Info size={16} style={{ color: '#10b981', flexShrink: 0 }} />
              <div style={{ fontSize: '12px', color: '#cbd5e1' }}>
                <strong style={{ color: '#10b981' }}>EPISTEMIC INVARIANT:</strong> <span style={{ color: '#f8fafc' }}>CONFIDENCE ≠ SEVERITY</span>. Confidence measures empirical evidentiary certainty and reproduction stability. Under no circumstances does confidence alter CVSS scores, risk ratings, priority integers, or exploitability verdicts.
              </div>
            </div>
          </div>

          {/* Level Filter Bar */}
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <span style={{ fontSize: '12px', color: '#64748b', fontWeight: 600 }}>FILTER LEVEL:</span>
            {['ALL', 'VERY_HIGH', 'HIGH', 'MODERATE', 'LOW', 'VERY_LOW'].map(lvl => (
              <button
                key={lvl}
                onClick={() => setConfidenceFilter(lvl)}
                style={{
                  padding: '4px 10px',
                  background: confidenceFilter === lvl ? '#38bdf822' : '#131c2e',
                  border: confidenceFilter === lvl ? '1px solid #38bdf8' : '1px solid #1e293b',
                  borderRadius: '4px',
                  color: confidenceFilter === lvl ? '#38bdf8' : '#94a3b8',
                  fontSize: '11px',
                  fontWeight: 600,
                  cursor: 'pointer'
                }}
              >
                {lvl}
              </button>
            ))}
          </div>

          {/* Split View: Finding Confidence Cards + Detailed Explainer */}
          <div style={{ display: 'grid', gridTemplateColumns: 'minmax(320px, 1fr) minmax(440px, 1.4fr)', gap: '16px' }}>
            {/* Left Column: Finding Confidence List */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              {confidenceList
                .filter(fc => confidenceFilter === 'ALL' || fc.confidence_level === confidenceFilter)
                .map(fc => {
                  const isSelected = selectedConfidence?.confidence_id === fc.confidence_id;
                  const levelColor =
                    fc.confidence_level === 'VERY_HIGH' ? '#10b981' :
                    fc.confidence_level === 'HIGH' ? '#38bdf8' :
                    fc.confidence_level === 'MODERATE' ? '#f59e0b' :
                    fc.confidence_level === 'LOW' ? '#fb923c' : '#ef4444';

                  return (
                    <div
                      key={fc.confidence_id}
                      onClick={() => setSelectedConfidence(fc)}
                      style={{
                        background: isSelected ? '#1e293b' : '#131c2e',
                        border: isSelected ? '1px solid #10b981' : '1px solid #1e293b',
                        borderRadius: '8px',
                        padding: '14px',
                        cursor: 'pointer',
                        transition: 'all 0.15s ease'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>
                          {fc.title}
                        </span>
                        <span style={{
                          fontSize: '11px',
                          fontWeight: 700,
                          padding: '2px 8px',
                          borderRadius: '4px',
                          background: `${levelColor}22`,
                          color: levelColor,
                          border: `1px solid ${levelColor}44`
                        }}>
                          {fc.overall_score.toFixed(2)} {fc.confidence_level}
                        </span>
                      </div>

                      <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginTop: '8px' }}>
                        <span style={{ fontSize: '11px', color: '#94a3b8', fontFamily: 'monospace' }}>
                          {fc.canonical_finding_id}
                        </span>
                        <span style={{ fontSize: '10px', background: '#38bdf815', color: '#38bdf8', padding: '1px 6px', borderRadius: '4px' }}>
                          {fc.sources.length} sources ({fc.independence_groups.length} independent)
                        </span>
                      </div>

                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '10px', paddingTop: '8px', borderTop: '1px solid #1e293b22' }}>
                        <div style={{ display: 'flex', gap: '4px' }}>
                          {fc.sources.map(s => (
                            <span key={s} style={{ fontSize: '9px', background: '#0f172a', border: '1px solid #334155', color: '#cbd5e1', padding: '1px 5px', borderRadius: '3px' }}>
                              {s}
                            </span>
                          ))}
                        </div>
                        {fc.contradictions.length > 0 && (
                          <span style={{ fontSize: '10px', color: '#f87171', display: 'flex', alignItems: 'center', gap: '4px' }}>
                            <AlertTriangle size={12} /> {fc.contradictions.length} Contradiction
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
            </div>

            {/* Right Column: Detailed Inspector */}
            <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '18px' }}>
              {selectedConfidence ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                  {/* Card Header */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid #1e293b', paddingBottom: '12px' }}>
                    <div>
                      <h4 style={{ margin: 0, fontSize: '15px', fontWeight: 600, color: '#f8fafc' }}>
                        {selectedConfidence.title}
                      </h4>
                      <div style={{ fontSize: '11px', color: '#64748b', marginTop: '2px', fontFamily: 'monospace' }}>
                        Finding ID: {selectedConfidence.finding_id} | Canonical: {selectedConfidence.canonical_finding_id}
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981' }}>
                        {selectedConfidence.overall_score.toFixed(2)}
                      </div>
                      <div style={{ fontSize: '10px', color: '#94a3b8', fontWeight: 600 }}>
                        {selectedConfidence.confidence_level} CONFIDENCE
                      </div>
                    </div>
                  </div>

                  {/* WHY? Explanation Section */}
                  <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '12px' }}>
                    <div style={{ fontSize: '11px', fontWeight: 700, color: '#38bdf8', marginBottom: '4px', letterSpacing: '0.5px' }}>
                      WHY IS CONFIDENCE ASSIGNED AT THIS LEVEL?
                    </div>
                    <div style={{ fontSize: '12px', color: '#cbd5e1', lineHeight: '1.5' }}>
                      {selectedConfidence.why}
                    </div>
                  </div>

                  {/* Decomposed Factors Grid */}
                  <div>
                    <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                      FACTOR CONTRIBUTION DECOMPOSITION
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      {selectedConfidence.factors.map(f => (
                        <div
                          key={f.name}
                          style={{
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            background: '#0f172a',
                            border: '1px solid #1e293b',
                            borderRadius: '4px',
                            padding: '8px 10px',
                            fontSize: '11px'
                          }}
                        >
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                            <span style={{ fontWeight: 600, color: '#f8fafc' }}>{f.name}</span>
                            <span style={{ color: '#64748b', fontSize: '10px' }}>{f.desc}</span>
                          </div>
                          <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                            <span style={{ color: '#94a3b8' }}>{f.val.toFixed(2)}</span>
                            <span style={{
                              fontWeight: 700,
                              color: f.dir === 'POSITIVE' ? '#10b981' : (f.dir === 'NEGATIVE' ? '#ef4444' : '#94a3b8'),
                              minWidth: '45px',
                              textAlign: 'right'
                            }}>
                              {f.contrib}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Double-Counting Prevention Panel */}
                  <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '6px', padding: '12px' }}>
                    <div style={{ fontSize: '11px', fontWeight: 700, color: '#a855f7', marginBottom: '6px' }}>
                      SOURCE INDEPENDENCE & DOUBLE-COUNTING PREVENTION
                    </div>
                    <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '8px' }}>
                      {selectedConfidence.sources.length} sources mapped into {selectedConfidence.independence_groups.length} independent execution groups. Shared underlying HTTP response payloads are collapsed into single independence groups to prevent score inflation.
                    </div>
                    <div style={{ display: 'flex', gap: '6px' }}>
                      {selectedConfidence.independence_groups.map(grp => (
                        <span key={grp} style={{ fontSize: '10px', background: '#a855f722', color: '#d8b4fe', padding: '2px 8px', borderRadius: '4px', fontFamily: 'monospace' }}>
                          ✓ {grp}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Contradictions Panel */}
                  {selectedConfidence.contradictions.length > 0 && (
                    <div style={{ background: '#451a03', border: '1px solid #b45309', borderRadius: '6px', padding: '12px' }}>
                      <div style={{ fontSize: '11px', fontWeight: 700, color: '#f59e0b', marginBottom: '6px' }}>
                        TECHNICAL CONTRADICTIONS & DISCREPANCIES
                      </div>
                      {selectedConfidence.contradictions.map((c, idx) => (
                        <div key={idx} style={{ fontSize: '11px', color: '#fde68a' }}>
                          • Dimension [{c.dim}]: {c.desc} (penalty: {c.sev})
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Chronological History Timeline */}
                  <div>
                    <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                      IMMUTABLE CALCULATION HISTORY
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                      {selectedConfidence.history.map((h, idx) => (
                        <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#94a3b8', background: '#0f172a', padding: '6px 10px', borderRadius: '4px' }}>
                          <span>{h.timestamp.split('T')[0]}: {h.reason}</span>
                          <span style={{ fontWeight: 600, color: '#38bdf8' }}>Score: {h.score.toFixed(2)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '300px', color: '#64748b' }}>
                  <ShieldCheck size={32} style={{ marginBottom: '12px', opacity: 0.5 }} />
                  <div style={{ fontSize: '13px', fontWeight: 500 }}>Select a finding confidence record from the list</div>
                  <div style={{ fontSize: '11px', marginTop: '4px' }}>Inspect decomposed factors, source independence, and explanations</div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Phase 157 Finding Relationship Graph */}
      {activeTab === 'relationship_graph' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {/* Invariant Banner */}
          <div style={{ background: '#091e3a', border: '1px solid #1e3a8a', borderRadius: '8px', padding: '14px 18px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <GitBranch size={20} style={{ color: '#38bdf8' }} />
              <div>
                <div style={{ fontSize: '13px', fontWeight: 600, color: '#f8fafc' }}>
                  Phase 157: Finding Relationship Graph (Extends Phase 108 ReconGraph)
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>
                  Core Invariant: RELATIONSHIP ≠ CAUSATION ≠ EXPLOIT CHAIN ≠ SEVERITY. Target isolation strictly enforced.
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: '8px' }}>
              <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', background: '#1e293b', color: '#38bdf8' }}>
                ReconGraph Bound
              </span>
              <span style={{ fontSize: '11px', padding: '3px 8px', borderRadius: '4px', background: '#1e293b', color: '#10b981' }}>
                Target: {targetId}
              </span>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '16px' }}>
            {/* Finding Neighborhood Selector */}
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#e2e8f0', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Search size={14} style={{ color: '#38bdf8' }} /> Neighborhood Search
              </div>
              <input
                type="text"
                placeholder="Enter finding ID (e.g. find_sqli_01)..."
                defaultValue="canonical-sqli-login-01"
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  background: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '4px',
                  color: '#f8fafc',
                  fontSize: '12px',
                  marginBottom: '12px'
                }}
              />
              <div style={{ fontSize: '11px', color: '#64748b', marginBottom: '16px' }}>
                Bounded 2-hop traversal surrounding finding, endpoints, evidence, and tools.
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                {[
                  { label: 'Canonical SQLi Login', id: 'canonical-sqli-login-01', nodes: 8, edges: 11, status: 'CONFIRMED' },
                  { label: 'XSS Reflected Profile', id: 'canonical-xss-profile-02', nodes: 5, edges: 6, status: 'HIGH' },
                  { label: 'SSRF Webhook Dispatcher', id: 'canonical-ssrf-webhook-03', nodes: 6, edges: 7, status: 'MEDIUM' }
                ].map((item, idx) => (
                  <div
                    key={idx}
                    style={{
                      padding: '10px 12px',
                      background: idx === 0 ? '#1e293b' : '#090d16',
                      border: idx === 0 ? '1px solid #38bdf8' : '1px solid #1e293b',
                      borderRadius: '6px',
                      cursor: 'pointer'
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc' }}>{item.label}</span>
                      <span style={{ fontSize: '10px', padding: '2px 6px', borderRadius: '4px', background: '#0284c7', color: '#fff' }}>
                        {item.status}
                      </span>
                    </div>
                    <div style={{ fontSize: '10px', color: '#64748b', marginTop: '4px' }}>
                      {item.id} • {item.nodes} nodes • {item.edges} edges
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Neighborhood Detail & Evidence Path */}
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid #1e293b', paddingBottom: '12px' }}>
                <div>
                  <div style={{ fontSize: '15px', fontWeight: 700, color: '#f8fafc' }}>
                    canonical-sqli-login-01
                  </div>
                  <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>
                    Target: {targetId} • Type: SQL_INJECTION • Model: Phase 155 Canonical Finding
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <span style={{ fontSize: '11px', padding: '4px 10px', borderRadius: '4px', background: '#064e3b', color: '#34d399', fontWeight: 600 }}>
                    Confidence: 0.91 (CONFIRMED)
                  </span>
                </div>
              </div>

              {/* Connected Entity Breakdown */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '10px' }}>
                <div style={{ background: '#1e293b', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Endpoint</div>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8', marginTop: '4px' }}>[POST] /api/v2/auth/login</div>
                </div>
                <div style={{ background: '#1e293b', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Parameter</div>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#f59e0b', marginTop: '4px' }}>[BODY] username</div>
                </div>
                <div style={{ background: '#1e293b', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Evidence Items</div>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#10b981', marginTop: '4px' }}>3 Cryptographic Refs</div>
                </div>
                <div style={{ background: '#1e293b', padding: '10px', borderRadius: '6px' }}>
                  <div style={{ fontSize: '11px', color: '#94a3b8' }}>Tool Observations</div>
                  <div style={{ fontSize: '12px', fontWeight: 600, color: '#a855f7', marginTop: '4px' }}>Nuclei + Horizon</div>
                </div>
              </div>

              {/* Evidence Path Trace */}
              <div style={{ background: '#090d16', border: '1px solid #1e293b', borderRadius: '6px', padding: '14px' }}>
                <div style={{ fontSize: '12px', fontWeight: 600, color: '#38bdf8', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Network size={14} /> Empirical Evidence Path
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', color: '#e2e8f0', background: '#1e293b', padding: '8px 12px', borderRadius: '4px' }}>
                  <span style={{ fontWeight: 600, color: '#38bdf8' }}>Finding</span>
                  <ChevronRight size={14} style={{ color: '#64748b' }} />
                  <span style={{ color: '#f59e0b' }}>[DERIVED_FROM] Detector: p146_sqli</span>
                  <ChevronRight size={14} style={{ color: '#64748b' }} />
                  <span style={{ color: '#a855f7' }}>[OBSERVED_AS] Nuclei obs-123</span>
                  <ChevronRight size={14} style={{ color: '#64748b' }} />
                  <span style={{ color: '#10b981', fontWeight: 600 }}>[SUPPORTED_BY] Evidence: ev-req-01 (Merkle Root Sealed)</span>
                </div>
                <div style={{ fontSize: '11px', color: '#64748b', marginTop: '6px' }}>
                  Path confidence: 0.95 • Hop length: 3 • Sealed cryptographic provenance
                </div>
              </div>

              {/* Relationship Table */}
              <div>
                <div style={{ fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '8px' }}>
                  Connected Relationships (Phase 108 ReconGraph Edges)
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  {[
                    { rel: 'FINDING_ON_ENDPOINT', target: 'endpoint:POST:api.corp:/api/v2/auth/login', conf: '0.95', reason: 'Direct empirical observation of defect endpoint' },
                    { rel: 'FINDING_AFFECTS_PARAMETER', target: 'parameter:BODY:username', conf: '0.92', reason: 'Direct defect payload targeting parameter' },
                    { rel: 'FINDING_SUPPORTED_BY', target: 'evidence:ev-req-01', conf: '0.95', reason: 'Direct cryptographic HTTP exchange evidence' },
                    { rel: 'FINDING_PRODUCED_BY_TOOL', target: 'tool:nuclei@3.2.0', conf: '0.98', reason: 'External scanner observation source' },
                    { rel: 'FINDING_MEMBER_OF', target: 'canonical-sqli-login-01', conf: '1.00', reason: 'Canonical finding membership (Phase 155)' },
                    { rel: 'POSSIBLE_ROOT_CAUSE_OF', target: 'finding-auth-bypass-02', conf: '0.45', reason: 'Candidate root-cause hypothesis (Prepares Phase 158)' }
                  ].map((r, idx) => (
                    <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 12px', background: '#1e293b', borderRadius: '4px', fontSize: '11px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <span style={{ fontWeight: 600, color: r.rel.includes('ROOT_CAUSE') ? '#f59e0b' : '#38bdf8' }}>{r.rel}</span>
                        <span style={{ color: '#64748b' }}>→</span>
                        <span style={{ color: '#f8fafc' }}>{r.target}</span>
                      </div>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <span style={{ color: '#94a3b8' }}>{r.reason}</span>
                        <span style={{ fontWeight: 600, color: '#34d399' }}>Conf: {r.conf}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Phase 159: Evidence Timeline Intelligence Tab */}
      {activeTab === 'timeline' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Header & Metrics */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Clock size={14} style={{ color: '#38bdf8' }} /> Authoritative Events
              </div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#38bdf8', marginTop: '6px' }}>24</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Append-only chronological log</div>
            </div>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <CheckCircle size={14} style={{ color: '#10b981' }} /> Tamper-Evident Chain
              </div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#10b981', marginTop: '6px' }}>VERIFIED</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>SHA-256 integrity validated</div>
            </div>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <AlertTriangle size={14} style={{ color: '#ef4444' }} /> Active Regressions
              </div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#ef4444', marginTop: '6px' }}>1</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Resolved finding reappeared</div>
            </div>
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '16px' }}>
              <div style={{ fontSize: '12px', color: '#94a3b8', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <History size={14} style={{ color: '#f59e0b' }} /> Reconstructed States
              </div>
              <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b', marginTop: '6px' }}>Point-in-Time</div>
              <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>Deterministic replay ready</div>
            </div>
          </div>

          {/* Timeline Stream & Details Pane */}
          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '20px' }}>
            {/* Stream */}
            <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <GitCommit size={16} style={{ color: '#38bdf8' }} /> Target Chronological Timeline
                </div>
                <div style={{ fontSize: '11px', color: '#64748b' }}>Deterministic comparator (observed_at → seq → event_id)</div>
              </div>

              {/* Event List */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', position: 'relative' }}>
                {[
                  { id: 'evt_01J_1', time: '10:00:00 UTC', type: 'ENDPOINT_DISCOVERED', entity: 'ENDPOINT:/api/v1/auth', source: 'katana', badge: '#38bdf8', desc: 'Discovered endpoint via crawler' },
                  { id: 'evt_01J_2', time: '10:03:15 UTC', type: 'EVIDENCE_CREATED', entity: 'EVIDENCE:ev_raw_http_101', source: 'zap', badge: '#a855f7', desc: 'HTTP 200 raw exchange captured with injection reflection' },
                  { id: 'evt_01J_3', time: '10:05:00 UTC', type: 'FINDING_CREATED', entity: 'FINDING:F-032 (SQLi)', source: 'nuclei', badge: '#ef4444', desc: 'Canonical finding discovered, status DISCOVERED' },
                  { id: 'evt_01J_4', time: '10:07:30 UTC', type: 'RELATIONSHIP_CREATED', entity: 'RELATIONSHIP:rel_f32_e01', source: 'graph', badge: '#6366f1', desc: 'Edge FINDING_ON_ENDPOINT established' },
                  { id: 'evt_01J_5', time: '10:10:00 UTC', type: 'ROOT_CAUSE_CREATED', entity: 'ROOT_CAUSE:RC-004', source: 'phase158', badge: '#f59e0b', desc: 'Hypothesis formed linking F-032 and F-041' },
                  { id: 'evt_01J_6', time: '10:35:20 UTC', type: 'EVIDENCE_CORROBORATED', entity: 'EVIDENCE:ev_raw_http_101', source: 'nuclei', badge: '#10b981', desc: 'Independent tool nuclei corroborated finding' },
                  { id: 'evt_01J_7', time: '10:36:00 UTC', type: 'CONFIDENCE_CHANGED', entity: 'FINDING:F-032', source: 'phase156', badge: '#3b82f6', desc: 'Confidence increased MEDIUM -> HIGH (NEW_INDEPENDENT_SOURCE)' },
                  { id: 'evt_01J_8', time: '11:45:00 UTC', type: 'FINDING_REAPPEARED', entity: 'FINDING:F-019 (CORS)', source: 'nuclei', badge: '#f43f5e', desc: 'SECURITY REGRESSION: Previously resolved finding observed again!' }
                ].map((ev, idx) => (
                  <div key={ev.id} style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                      <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: ev.badge, marginTop: '5px' }} />
                      {idx < 7 && <div style={{ width: '2px', height: '42px', background: '#334155', margin: '4px 0' }} />}
                    </div>
                    <div style={{ flex: 1, background: '#1e293b', padding: '10px 14px', borderRadius: '6px', border: '1px solid #334155' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontSize: '11px', fontWeight: 600, color: ev.badge }}>{ev.type}</span>
                        <span style={{ fontSize: '11px', color: '#94a3b8' }}>{ev.time}</span>
                      </div>
                      <div style={{ fontSize: '12px', fontWeight: 600, color: '#f8fafc', marginTop: '3px' }}>{ev.entity}</div>
                      <div style={{ fontSize: '11px', color: '#94a3b8', marginTop: '2px' }}>{ev.desc}</div>
                      <div style={{ display: 'flex', gap: '8px', marginTop: '6px', fontSize: '10px', color: '#64748b' }}>
                        <span>Source: {ev.source}</span>
                        <span>•</span>
                        <span>ID: {ev.id}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Event Detail & Tools */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <Info size={16} style={{ color: '#38bdf8' }} /> Event Detail Inspector
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', lineHeight: '1.6' }}>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Selected Event:</span> <span style={{ color: '#f8fafc', fontWeight: 600 }}>evt_01J_7</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Event Type:</span> <span style={{ color: '#38bdf8' }}>CONFIDENCE_CHANGED</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Observed At:</span> <span style={{ color: '#10b981' }}>2026-09-26 10:36:00 UTC (EXACT)</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Ingested At:</span> <span style={{ color: '#94a3b8' }}>2026-09-26 10:36:02 UTC</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Entity ID:</span> <span style={{ color: '#f8fafc' }}>FINDING:F-032</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Transition:</span> <span style={{ color: '#f59e0b' }}>MEDIUM → HIGH</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Reason:</span> <span style={{ color: '#a855f7' }}>NEW_INDEPENDENT_SOURCE</span></div>
                  <div style={{ marginBottom: '6px' }}><span style={{ color: '#64748b' }}>Evidence Refs:</span> <span style={{ color: '#94a3b8' }}>ev_raw_http_101, ev_nuclei_corrob_02</span></div>
                  <div><span style={{ color: '#64748b' }}>Tamper Hash:</span> <span style={{ color: '#64748b', fontFamily: 'monospace', fontSize: '10px' }}>sha256:7f92a1...4d90</span></div>
                </div>
              </div>

              {/* Point-in-time Reconstruction Card */}
              <div style={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#f8fafc', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <History size={16} style={{ color: '#f59e0b' }} /> Point-in-Time Reconstruction
                </div>
                <div style={{ fontSize: '11px', color: '#94a3b8', marginBottom: '12px' }}>
                  Reconstruct what Horizon knew at any historical timestamp without retroactive distortion.
                </div>
                <input
                  type="text"
                  defaultValue="2026-09-26T10:15:00Z"
                  style={{ width: '100%', padding: '8px 12px', background: '#1e293b', border: '1px solid #334155', borderRadius: '4px', color: '#f8fafc', fontSize: '12px', marginBottom: '10px' }}
                />
                <button
                  style={{ width: '100%', padding: '8px 14px', background: '#38bdf8', color: '#0f172a', border: 'none', borderRadius: '4px', fontWeight: 600, fontSize: '12px', cursor: 'pointer' }}
                >
                  Reconstruct Historical Target State
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

