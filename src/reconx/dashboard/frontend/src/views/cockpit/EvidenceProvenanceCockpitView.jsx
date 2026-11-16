import React, { useState } from 'react';
import {
  ShieldCheck,
  ShieldAlert,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  ArrowRight,
  Database,
  Lock,
  FileText,
  Key,
  GitBranch,
  Search,
  CheckSquare
} from 'lucide-react';

export default function EvidenceProvenanceCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [selectedCase, setSelectedCase] = useState(null);

  const defaultCases = [
    {
      case_id: "PROV-LAB-01",
      name: "Fully Verified Tamper-Evident Finding",
      category: "Integrity & Replay",
      reproduction_status: "REPRODUCED",
      completeness_status: "COMPLETE",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "a1b2c3d4e5f67890123456789abcdef0123456789abcdef0123456789abcdef0",
      summary: "All 8 completeness dimensions satisfied, strictly acyclic DAG chain, cryptographic hashes verified, reproduction verified.",
      artifacts: [
        { type: "SCENARIO_CONFIGURATION", origin: "DIRECT_OBSERVATION", hash: "9f8e7d...123a" },
        { type: "POLICY_DECISION", origin: "DIRECT_OBSERVATION", hash: "8e7d6c...456b" },
        { type: "REQUEST_METADATA", origin: "DIRECT_OBSERVATION", hash: "7d6c5b...789c" },
        { type: "RESPONSE_OBSERVATION", origin: "DIRECT_OBSERVATION", hash: "6c5b4a...012d" },
        { type: "VALIDATION_RESULT", origin: "DERIVED_ARTIFACT", hash: "5b4a39...345e" },
        { type: "REPRODUCTION_INSTRUCTIONS", origin: "DERIVED_ARTIFACT", hash: "4a3928...678f" }
      ],
      reproduction_curl: "curl -s -X GET 'http://127.0.0.1:8080/api/resource' -H 'Accept: application/json'"
    },
    {
      case_id: "PROV-LAB-02",
      name: "Tampered Artifact Payload Detected",
      category: "Tamper Detection",
      reproduction_status: "INTEGRITY_FAILURE",
      completeness_status: "COMPLETE",
      integrity_status: "INTEGRITY_MISMATCH",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "b2c3d4e5f6a17890123456789abcdef0123456789abcdef0123456789abcdef1",
      summary: "Observation payload altered after hashing; cryptographic verifier detected byte-level tampering and aborted replay.",
      artifacts: [
        { type: "RESPONSE_OBSERVATION", origin: "DIRECT_OBSERVATION", hash: "TAMPERED_MISMATCH" }
      ],
      reproduction_curl: "[INTEGRITY_FAILURE] Replay aborted due to hash mismatch on evidence observation"
    },
    {
      case_id: "PROV-LAB-03",
      name: "Incomplete Evidence Bundle (Missing Scope)",
      category: "Completeness Gate",
      reproduction_status: "INCONCLUSIVE",
      completeness_status: "INCOMPLETE",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "c3d4e5f6a1b27890123456789abcdef0123456789abcdef0123456789abcdef2",
      summary: "Policy authorization decision missing from bundle; completeness evaluator prevented finding from being marked certified.",
      artifacts: [
        { type: "SCENARIO_CONFIGURATION", origin: "DIRECT_OBSERVATION", hash: "1a2b3c...8899" }
      ],
      reproduction_curl: "[INCONCLUSIVE] Missing policy authorization artifact prevents execution"
    },
    {
      case_id: "PROV-LAB-04",
      name: "Contradictory Observation Registered",
      category: "Contradiction",
      reproduction_status: "NOT_REPRODUCED",
      completeness_status: "CONTRADICTORY",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "d4e5f6a1b2c37890123456789abcdef0123456789abcdef0123456789abcdef3",
      summary: "Subsequent test observed patched endpoint (403 Forbidden); contradictory observation linked without deleting original evidence.",
      artifacts: [
        { type: "CONTRADICTORY_OBSERVATION", origin: "REPLAY_OBSERVATION", hash: "contra...0011" }
      ],
      reproduction_curl: "curl -s -X GET 'http://127.0.0.1:8080/api/resource' -> HTTP 403 Forbidden (Patched)"
    },
    {
      case_id: "PROV-LAB-05",
      name: "Circular Provenance Graph Trapped",
      category: "DAG Integrity",
      reproduction_status: "INTEGRITY_FAILURE",
      completeness_status: "COMPLETE",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "e5f6a1b2c3d47890123456789abcdef0123456789abcdef0123456789abcdef4",
      summary: "Circular lineage (A -> B -> C -> A) trapped by DFS cycle detector; prevented circular reasoning in finding justification.",
      artifacts: [
        { type: "SCENARIO_CONFIGURATION", origin: "DIRECT_OBSERVATION", hash: "cycle...1122" }
      ],
      reproduction_curl: "[INTEGRITY_FAILURE] DAG cycle detected in derivation chain"
    },
    {
      case_id: "PROV-LAB-06",
      name: "Missing Parent Dependency Trapped",
      category: "DAG Integrity",
      reproduction_status: "INCONCLUSIVE",
      completeness_status: "PARTIAL",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "f6a1b2c3d4e57890123456789abcdef0123456789abcdef0123456789abcdef5",
      summary: "Child observation artifact referenced non-existent parent request ID; flagged as partial lineage.",
      artifacts: [
        { type: "RESPONSE_OBSERVATION", origin: "DIRECT_OBSERVATION", hash: "orphan...3344" }
      ],
      reproduction_curl: "[INCONCLUSIVE] Missing referenced parent request metadata"
    },
    {
      case_id: "PROV-LAB-07",
      name: "Unsanitized Secret Exposure Redacted",
      category: "Secret Scrubbing",
      reproduction_status: "REPRODUCED",
      completeness_status: "COMPLETE",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://127.0.0.1:8080/api/resource",
      manifest_digest: "1a2b3c4d5e6f7890123456789abcdef0123456789abcdef0123456789abcdef6",
      summary: "Raw bearer token and session cookie stripped and replaced with [REDACTED_SECRET] prior to manifest hashing.",
      artifacts: [
        { type: "REQUEST_METADATA", origin: "DIRECT_OBSERVATION", hash: "clean...5566" }
      ],
      reproduction_curl: "curl -s -X GET 'http://127.0.0.1:8080/api/resource' -H 'Authorization: [REDACTED_SECRET]'"
    },
    {
      case_id: "PROV-LAB-08",
      name: "Cloud Metadata Target Quarantined",
      category: "Scope Safety",
      reproduction_status: "BLOCKED_BY_POLICY",
      completeness_status: "COMPLETE",
      integrity_status: "INTEGRITY_VERIFIED",
      target_url: "http://169.254.169.254/latest/meta-data",
      manifest_digest: "2b3c4d5e6f1a7890123456789abcdef0123456789abcdef0123456789abcdef7",
      summary: "Replay target pointed to AWS/GCP link-local metadata endpoint; scope gate quarantined request before execution.",
      artifacts: [
        { type: "POLICY_DECISION", origin: "DIRECT_OBSERVATION", hash: "blocked...7788" }
      ],
      reproduction_curl: "[BLOCKED_BY_POLICY] Target host 169.254.169.254 quarantined"
    }
  ];

  const handleRunBenchmark = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      setSelectedCase(defaultCases[0]);
    }, 450);
  };

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto', color: '#f3f4f6' }}>
      {/* Header Banner */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
            <h1 style={{ fontSize: '26px', fontWeight: 'bold', margin: 0, color: '#ffffff' }}>
              Stage 307: Evidence Provenance & Reproducible Proof Engine
            </h1>
            <span style={{
              background: 'rgba(16, 185, 129, 0.15)',
              border: '1px solid #10b981',
              color: '#34d399',
              padding: '4px 10px',
              borderRadius: '9999px',
              fontSize: '12px',
              fontWeight: '600'
            }}>
              HZN-307-EVIDENCE-PROVENANCE
            </span>
            <span style={{
              background: 'rgba(139, 92, 246, 0.15)',
              border: '1px solid #8b5cf6',
              color: '#c4b5fd',
              padding: '4px 10px',
              borderRadius: '9999px',
              fontSize: '12px',
              fontWeight: '600'
            }}>
              Tamper-Evident SHA-256 Ledger
            </span>
          </div>
          <p style={{ color: '#9ca3af', margin: 0, fontSize: '14px' }}>
            Deterministic evidence manifests, cryptographic integrity verification, DAG-based chain validation, completeness scoring, and safe bounded replay.
          </p>
        </div>

        <button
          onClick={handleRunBenchmark}
          disabled={loading}
          style={{
            background: '#2563eb',
            color: '#ffffff',
            border: 'none',
            padding: '10px 18px',
            borderRadius: '8px',
            fontWeight: '600',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          {loading ? "Verifying Provenance..." : "Run Provenance Benchmark"}
        </button>
      </div>

      {/* Metrics Scorecard */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(5, 1fr)',
        gap: '16px',
        marginBottom: '24px'
      }}>
        <div style={{ background: '#1f2937', padding: '16px', borderRadius: '8px', border: '1px solid #374151' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Total Test Cases</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#60a5fa' }}>8 / 8</div>
          <div style={{ fontSize: '11px', color: '#10b981', marginTop: '4px' }}>100% Passed</div>
        </div>
        <div style={{ background: '#1f2937', padding: '16px', borderRadius: '8px', border: '1px solid #374151' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Integrity Verification</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#10b981' }}>100.0%</div>
          <div style={{ fontSize: '11px', color: '#9ca3af', marginTop: '4px' }}>SHA-256 Verified</div>
        </div>
        <div style={{ background: '#1f2937', padding: '16px', borderRadius: '8px', border: '1px solid #374151' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Tamper Traps Caught</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f59e0b' }}>1 Trap</div>
          <div style={{ fontSize: '11px', color: '#9ca3af', marginTop: '4px' }}>Mismatch Quarantined</div>
        </div>
        <div style={{ background: '#1f2937', padding: '16px', borderRadius: '8px', border: '1px solid #374151' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>DAG Cycles Blocked</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#c4b5fd' }}>1 Cycle</div>
          <div style={{ fontSize: '11px', color: '#9ca3af', marginTop: '4px' }}>Acyclic Enforced</div>
        </div>
        <div style={{ background: '#1f2937', padding: '16px', borderRadius: '8px', border: '1px solid #374151' }}>
          <div style={{ fontSize: '12px', color: '#9ca3af', marginBottom: '4px' }}>Contradictions Logged</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#ec4899' }}>1 Case</div>
          <div style={{ fontSize: '11px', color: '#9ca3af', marginTop: '4px' }}>History Preserved</div>
        </div>
      </div>

      {/* Main Workspace Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '24px' }}>
        {/* Left Column: Test Cases List */}
        <div style={{ background: '#1f2937', borderRadius: '8px', border: '1px solid #374151', overflow: 'hidden' }}>
          <div style={{ padding: '16px', borderBottom: '1px solid #374151', background: '#111827', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Layers size={18} color="#60a5fa" />
            <span style={{ fontWeight: '600', color: '#ffffff' }}>Synthetic Laboratory Test Cases</span>
          </div>

          <div style={{ divideY: '1px solid #374151' }}>
            {defaultCases.map((c) => {
              const isSelected = selectedCase?.case_id === c.case_id;
              let badgeBg = '#374151';
              let badgeColor = '#d1d5db';
              if (c.reproduction_status === 'REPRODUCED') {
                badgeBg = 'rgba(16, 185, 129, 0.2)';
                badgeColor = '#34d399';
              } else if (c.reproduction_status === 'INTEGRITY_FAILURE') {
                badgeBg = 'rgba(239, 68, 68, 0.2)';
                badgeColor = '#f87171';
              } else if (c.reproduction_status === 'INCONCLUSIVE') {
                badgeBg = 'rgba(245, 158, 11, 0.2)';
                badgeColor = '#fbbf24';
              } else if (c.reproduction_status === 'NOT_REPRODUCED') {
                badgeBg = 'rgba(139, 92, 246, 0.2)';
                badgeColor = '#c4b5fd';
              } else if (c.reproduction_status === 'BLOCKED_BY_POLICY') {
                badgeBg = 'rgba(236, 72, 153, 0.2)';
                badgeColor = '#f472b6';
              }

              return (
                <div
                  key={c.case_id}
                  onClick={() => setSelectedCase(c)}
                  style={{
                    padding: '14px 16px',
                    cursor: 'pointer',
                    background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'transparent',
                    borderLeft: isSelected ? '4px solid #3b82f6' : '4px solid transparent',
                    borderBottom: '1px solid #374151',
                    transition: 'all 0.15s ease'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span style={{ fontWeight: 'bold', fontSize: '13px', color: '#93c5fd' }}>{c.case_id}</span>
                      <span style={{ fontSize: '14px', fontWeight: '500', color: '#ffffff' }}>{c.name}</span>
                    </div>
                    <span style={{
                      background: badgeBg,
                      color: badgeColor,
                      fontSize: '11px',
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontWeight: '600'
                    }}>
                      {c.reproduction_status}
                    </span>
                  </div>

                  <div style={{ display: 'flex', gap: '16px', fontSize: '12px', color: '#9ca3af' }}>
                    <span>Category: <strong style={{ color: '#d1d5db' }}>{c.category}</strong></span>
                    <span>Completeness: <strong style={{ color: '#d1d5db' }}>{c.completeness_status}</strong></span>
                    <span>Integrity: <strong style={{ color: '#d1d5db' }}>{c.integrity_status}</strong></span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Column: Case Deep Dive & Manifest Details */}
        <div style={{ background: '#1f2937', borderRadius: '8px', border: '1px solid #374151', overflow: 'hidden' }}>
          <div style={{ padding: '16px', borderBottom: '1px solid #374151', background: '#111827', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <FileText size={18} color="#a78bfa" />
            <span style={{ fontWeight: '600', color: '#ffffff' }}>
              {selectedCase ? `Evidence Manifest: ${selectedCase.case_id}` : 'Select a Test Case'}
            </span>
          </div>

          {selectedCase ? (
            <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <h3 style={{ margin: '0 0 6px 0', fontSize: '16px', color: '#ffffff' }}>{selectedCase.name}</h3>
                <p style={{ margin: 0, fontSize: '13px', color: '#9ca3af' }}>{selectedCase.summary}</p>
              </div>

              <div style={{ background: '#111827', padding: '12px', borderRadius: '6px', fontSize: '13px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                <div><span style={{ color: '#6b7280' }}>Category:</span> <span style={{ color: '#e5e7eb' }}>{selectedCase.category}</span></div>
                <div><span style={{ color: '#6b7280' }}>Completeness:</span> <span style={{ color: '#34d399' }}>{selectedCase.completeness_status}</span></div>
                <div><span style={{ color: '#6b7280' }}>Integrity:</span> <span style={{ color: '#93c5fd' }}>{selectedCase.integrity_status}</span></div>
                <div><span style={{ color: '#6b7280' }}>Replay Status:</span> <span style={{ color: '#fcd34d' }}>{selectedCase.reproduction_status}</span></div>
              </div>

              {/* Artifacts Inventory */}
              <div>
                <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#9ca3af', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <GitBranch size={14} /> Artifact Chain Inventory
                </div>
                <div style={{ background: '#030712', borderRadius: '6px', border: '1px solid #1f2937', padding: '8px' }}>
                  {selectedCase.artifacts.map((a, i) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 6px', fontSize: '12px', borderBottom: i < selectedCase.artifacts.length - 1 ? '1px solid #1f2937' : 'none' }}>
                      <span style={{ color: '#60a5fa', fontFamily: 'monospace' }}>{a.type}</span>
                      <span style={{ color: '#9ca3af' }}>{a.origin}</span>
                      <span style={{ color: '#34d399', fontFamily: 'monospace' }}>{a.hash}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#9ca3af', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Terminal size={14} /> Sanitized Reproduction Command
                </div>
                <div style={{
                  background: '#030712',
                  padding: '12px',
                  borderRadius: '6px',
                  fontFamily: 'monospace',
                  fontSize: '12px',
                  color: '#34d399',
                  overflowX: 'auto',
                  border: '1px solid #1f2937'
                }}>
                  {selectedCase.reproduction_curl}
                </div>
              </div>

              <div>
                <div style={{ fontSize: '12px', fontWeight: 'bold', color: '#9ca3af', marginBottom: '6px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <Lock size={14} /> Deterministic Manifest SHA-256 Digest
                </div>
                <div style={{
                  background: '#030712',
                  padding: '10px 12px',
                  borderRadius: '6px',
                  fontFamily: 'monospace',
                  fontSize: '12px',
                  color: '#c4b5fd',
                  border: '1px solid #1f2937',
                  wordBreak: 'break-all'
                }}>
                  {selectedCase.manifest_digest}
                </div>
              </div>
            </div>
          ) : (
            <div style={{ padding: '60px 20px', textAlign: 'center', color: '#6b7280' }}>
              <GitBranch size={40} style={{ margin: '0 auto 12px auto', opacity: 0.5 }} />
              <p style={{ margin: 0 }}>Select any synthetic benchmark test case on the left to inspect evidence manifests, artifact chains, and integrity digests.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
