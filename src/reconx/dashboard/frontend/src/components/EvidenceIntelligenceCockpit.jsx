/**
 * Evidence Intelligence & Provenance Verification Cockpit Component (Stage 372).
 *
 * Provides operators with an authoritative evidence cockpit:
 * - Inventory of cryptographically verifiable evidence artifacts.
 * - Live streaming SHA-256 integrity verification with status badges.
 * - Safe preview inspection with credential redaction indicators.
 * - Directional relationship graph linking evidence to findings, assets, and investigations.
 * - Finding contradiction detection and objective dispute tracking.
 * - Report attestation manifests and markdown export.
 *
 * Stage Identifier: HZN-372-UNIFIED-EVIDENCE-INTELLIGENCE
 * Safety Invariant: HZN-372-SAFE-EVIDENCE-INTEGRITY
 */

import React, { useState, useEffect } from 'react';
import {
  listEvidence,
  getEvidence,
  verifyEvidenceIntegrity,
  captureEvidence,
  getEvidenceProvenance,
  getEvidenceRelationships,
  getInvestigationEvidenceGraph,
  auditStorageIntegrity,
  getEvidenceReportManifest,
  getEvidenceReportAppendix,
} from '../api/evidence';

export default function EvidenceIntelligenceCockpit({
  investigationId,
  findingId,
  assetId,
  onNavigateEntity,
}) {
  const [evidenceList, setEvidenceList] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters
  const [typeFilter, setTypeFilter] = useState('');
  const [integrityFilter, setIntegrityFilter] = useState('');
  const [validationFilter, setValidationFilter] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  // Selected item inspection
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [selectedProvenance, setSelectedProvenance] = useState(null);
  const [selectedRelationships, setSelectedRelationships] = useState([]);
  const [verifyingId, setVerifyingId] = useState(null);
  const [verificationResult, setVerificationResult] = useState(null);

  // Modals & Panels
  const [showCaptureModal, setShowCaptureModal] = useState(false);
  const [showStorageAudit, setShowStorageAudit] = useState(false);
  const [storageAuditData, setStorageAuditData] = useState(null);
  const [showExportModal, setShowExportModal] = useState(false);
  const [exportData, setExportData] = useState(null);
  const [activeTab, setActiveTab] = useState('inventory'); // inventory, graph, audit

  // New Evidence Form State
  const [newTitle, setNewTitle] = useState('');
  const [newSummary, setNewSummary] = useState('');
  const [newType, setNewType] = useState('HTTP_REQUEST_RESPONSE');
  const [newContent, setNewContent] = useState('');
  const [newMediaType, setNewMediaType] = useState('text/plain');
  const [newCapability, setNewCapability] = useState('');
  const [newValidationStatus, setNewValidationStatus] = useState('UNASSESSED');
  const [newSanitize, setNewSanitize] = useState(true);

  // Graph state
  const [graphData, setGraphData] = useState(null);
  const [graphLoading, setGraphLoading] = useState(false);

  const fetchEvidence = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listEvidence({
        investigation_id: investigationId || undefined,
        finding_id: findingId || undefined,
        asset_id: assetId || undefined,
        evidence_type: typeFilter || undefined,
        integrity_status: integrityFilter || undefined,
        validation_status: validationFilter || undefined,
        search: searchTerm || undefined,
      });
      setEvidenceList(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      console.error('Failed to load evidence artifacts:', err);
      setError('Unable to load evidence inventory. Showing local cached state.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvidence();
  }, [investigationId, findingId, assetId, typeFilter, integrityFilter, validationFilter, searchTerm]);

  const handleSelectEvidence = async (item) => {
    setSelectedEvidence(item);
    setVerificationResult(null);
    try {
      const [prov, rels] = await Promise.all([
        getEvidenceProvenance(item.evidence_id).catch(() => null),
        getEvidenceRelationships(item.evidence_id).catch(() => []),
      ]);
      setSelectedProvenance(prov);
      setSelectedRelationships(rels);
    } catch (e) {
      console.warn('Error loading evidence details:', e);
    }
  };

  const handleVerify = async (evidId) => {
    setVerifyingId(evidId);
    try {
      const res = await verifyEvidenceIntegrity(evidId, 'Operator UI');
      setVerificationResult(res);
      // Refresh inventory
      fetchEvidence();
      if (selectedEvidence && selectedEvidence.evidence_id === evidId) {
        setSelectedEvidence(prev => ({
          ...prev,
          integrity_status: res.result,
          last_verified_at: res.attempted_at,
        }));
      }
    } catch (err) {
      console.error('Verification failed:', err);
      setVerificationResult({
        result: 'ERROR',
        message: 'Cryptographic verification network request failed.',
      });
    } finally {
      setVerifyingId(null);
    }
  };

  const handleCaptureSubmit = async (e) => {
    e.preventDefault();
    if (!newTitle || !newContent) return;
    try {
      await captureEvidence({
        title: newTitle,
        summary: newSummary || newTitle,
        evidence_type: newType,
        content: newContent,
        media_type: newMediaType,
        source_capability_id: newCapability || undefined,
        investigation_id: investigationId || undefined,
        finding_ids: findingId ? [findingId] : [],
        asset_ids: assetId ? [assetId] : [],
        validation_status: newValidationStatus,
        sanitize_secrets: newSanitize,
      });
      setShowCaptureModal(false);
      setNewTitle('');
      setNewSummary('');
      setNewContent('');
      fetchEvidence();
    } catch (err) {
      alert('Failed to capture evidence: ' + err.message);
    }
  };

  const loadGraph = async () => {
    if (!investigationId) return;
    setGraphLoading(true);
    try {
      const data = await getInvestigationEvidenceGraph(investigationId);
      setGraphData(data);
    } catch (e) {
      console.error('Failed to load evidence graph:', e);
    } finally {
      setGraphLoading(false);
    }
  };

  const loadStorageAudit = async () => {
    try {
      const audit = await auditStorageIntegrity(false);
      setStorageAuditData(audit);
      setShowStorageAudit(true);
    } catch (e) {
      alert('Failed to audit storage: ' + e.message);
    }
  };

  const loadReportExport = async (format) => {
    if (!investigationId) return;
    try {
      if (format === 'manifest') {
        const manifest = await getEvidenceReportManifest(investigationId);
        setExportData({ format: 'json', content: JSON.stringify(manifest, null, 2) });
      } else {
        const appendix = await getEvidenceReportAppendix(investigationId);
        setExportData({ format: 'markdown', content: appendix.markdown });
      }
      setShowExportModal(true);
    } catch (e) {
      alert('Failed to generate export: ' + e.message);
    }
  };

  const getIntegrityBadge = (status) => {
    switch (status) {
      case 'VERIFIED':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-900/60 text-emerald-300 border border-emerald-700">✓ Verified</span>;
      case 'MISMATCH':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-rose-900/60 text-rose-300 border border-rose-700">⚠ Mismatch</span>;
      case 'UNAVAILABLE':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-900/60 text-amber-300 border border-amber-700">Content Missing</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-800 text-gray-300 border border-gray-700">Unverified</span>;
    }
  };

  const getValidationBadge = (status) => {
    switch (status) {
      case 'SUPPORTING':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-900/50 text-blue-300 border border-blue-700">Supports Finding</span>;
      case 'CONTRADICTING':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-900/50 text-purple-300 border border-purple-700">Contradicts Finding</span>;
      case 'INCONCLUSIVE':
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-800 text-gray-400 border border-gray-700">Inconclusive</span>;
      default:
        return <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-gray-800 text-gray-400">Unassessed</span>;
    }
  };

  return (
    <div className="bg-gray-950 text-gray-100 rounded-lg border border-gray-800 shadow-xl overflow-hidden flex flex-col min-h-[600px]">
      {/* Header & Verification Invariant Banner */}
      <div className="bg-gray-900/90 border-b border-gray-800 px-6 py-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
                <svg className="w-5 h-5 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
                </svg>
                Unified Evidence Intelligence & Provenance
              </span>
              <span className="text-xs px-2 py-0.5 bg-indigo-950/80 text-indigo-300 border border-indigo-800 rounded font-mono">
                Stage 372
              </span>
            </div>
            <p className="text-xs text-gray-400 mt-1">
              Cryptographically verified artifact chain of custody, secret redaction, and multi-entity relationship mapping.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowCaptureModal(true)}
              className="px-3 py-1.5 text-xs font-medium rounded bg-indigo-600 hover:bg-indigo-500 text-white transition-colors flex items-center gap-1.5"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
              </svg>
              Capture Evidence
            </button>
            <button
              onClick={loadStorageAudit}
              className="px-3 py-1.5 text-xs font-medium rounded bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700 transition-colors"
            >
              Storage Audit
            </button>
            {investigationId && (
              <div className="relative inline-block text-left">
                <button
                  onClick={() => loadReportExport('markdown')}
                  className="px-3 py-1.5 text-xs font-medium rounded bg-gray-800 hover:bg-gray-700 text-gray-200 border border-gray-700 transition-colors"
                >
                  Export Attestation
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Safety Boundary Callout */}
        <div className="mt-3 bg-indigo-950/40 border border-indigo-900/60 rounded px-3 py-2 text-xs text-indigo-200 flex items-start gap-2">
          <svg className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div>
            <strong className="font-semibold text-white">Cryptographic Integrity Invariant:</strong> Valid SHA-256 digest comparison proves only that stored content matches the recorded hash. It does <em>not</em> prove that an observation was truthful, that a target was authorized, or that a vulnerability exists.
          </div>
        </div>
      </div>

      {/* View Tabs */}
      <div className="flex border-b border-gray-800 bg-gray-900/40 px-6">
        <button
          onClick={() => setActiveTab('inventory')}
          className={`py-2.5 px-4 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'inventory'
              ? 'border-indigo-500 text-white'
              : 'border-transparent text-gray-400 hover:text-gray-200'
          }`}
        >
          Artifact Inventory ({total})
        </button>
        {investigationId && (
          <button
            onClick={() => {
              setActiveTab('graph');
              loadGraph();
            }}
            className={`py-2.5 px-4 text-xs font-medium border-b-2 transition-colors ${
              activeTab === 'graph'
                ? 'border-indigo-500 text-white'
                : 'border-transparent text-gray-400 hover:text-gray-200'
            }`}
          >
            Investigation Evidence Graph
          </button>
        )}
      </div>

      {/* Main Content Area */}
      {activeTab === 'inventory' && (
        <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
          {/* Left Table Panel */}
          <div className="flex-1 p-6 flex flex-col overflow-y-auto">
            {/* Filters Row */}
            <div className="flex flex-wrap items-center gap-3 mb-4">
              <input
                type="text"
                placeholder="Search title, summary, hash..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-3 py-1.5 focus:outline-none focus:border-indigo-500 w-52"
              />
              <select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Types</option>
                <option value="HTTP_REQUEST_RESPONSE">HTTP Req/Resp</option>
                <option value="VULNERABILITY_VALIDATION">Validation Probe</option>
                <option value="TOOL_STRUCTURED_OUTPUT">Tool Output</option>
                <option value="CONFIGURATION_OBSERVATION">Config Observation</option>
                <option value="USER_ANNOTATION">User Annotation</option>
              </select>
              <select
                value={integrityFilter}
                onChange={(e) => setIntegrityFilter(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Integrity States</option>
                <option value="VERIFIED">Verified</option>
                <option value="MISMATCH">Digest Mismatch</option>
                <option value="UNVERIFIED">Unverified</option>
                <option value="UNAVAILABLE">Unavailable</option>
              </select>
              <select
                value={validationFilter}
                onChange={(e) => setValidationFilter(e.target.value)}
                className="bg-gray-900 border border-gray-800 text-xs text-white rounded px-2.5 py-1.5 focus:outline-none focus:border-indigo-500"
              >
                <option value="">All Findings Validation</option>
                <option value="SUPPORTING">Supporting</option>
                <option value="CONTRADICTING">Contradicting</option>
                <option value="UNASSESSED">Unassessed</option>
              </select>

              {(typeFilter || integrityFilter || validationFilter || searchTerm) && (
                <button
                  onClick={() => {
                    setTypeFilter('');
                    setIntegrityFilter('');
                    setValidationFilter('');
                    setSearchTerm('');
                  }}
                  className="text-xs text-indigo-400 hover:text-indigo-300 ml-auto"
                >
                  Clear filters
                </button>
              )}
            </div>

            {/* Inventory Table */}
            {loading ? (
              <div className="flex-1 flex items-center justify-center text-gray-500 text-sm">
                Loading evidence inventory...
              </div>
            ) : evidenceList.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center border border-dashed border-gray-800 rounded-lg p-12 text-center text-gray-500">
                <svg className="w-10 h-10 mb-2 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p className="text-sm font-medium text-gray-400">No evidence artifacts found</p>
                <p className="text-xs mt-1">Capture new evidence or clear applied filters.</p>
              </div>
            ) : (
              <div className="border border-gray-800 rounded-lg overflow-hidden bg-gray-900/60">
                <table className="min-w-full divide-y divide-gray-800 text-left text-xs">
                  <thead className="bg-gray-900 text-gray-400 uppercase tracking-wider font-semibold">
                    <tr>
                      <th className="px-4 py-3">Artifact / Title</th>
                      <th className="px-3 py-3">Type</th>
                      <th className="px-3 py-3">SHA-256 Digest</th>
                      <th className="px-3 py-3">Size</th>
                      <th className="px-3 py-3">Integrity</th>
                      <th className="px-3 py-3">Validation</th>
                      <th className="px-3 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800">
                    {evidenceList.map((item) => {
                      const isSelected = selectedEvidence?.evidence_id === item.evidence_id;
                      return (
                        <tr
                          key={item.evidence_id}
                          onClick={() => handleSelectEvidence(item)}
                          className={`cursor-pointer transition-colors ${
                            isSelected ? 'bg-indigo-950/40 text-white' : 'hover:bg-gray-800/40 text-gray-300'
                          }`}
                        >
                          <td className="px-4 py-3">
                            <div className="font-semibold text-white flex items-center gap-1.5">
                              {item.title}
                              {item.is_redacted && (
                                <span className="text-[10px] px-1 py-0.2 bg-amber-950/70 text-amber-300 border border-amber-800 rounded" title="Redacted secrets">
                                  redacted
                                </span>
                              )}
                            </div>
                            <div className="text-[11px] font-mono text-gray-500 mt-0.5">{item.evidence_id}</div>
                          </td>
                          <td className="px-3 py-3">
                            <span className="text-gray-300 font-mono text-[11px]">{item.evidence_type}</span>
                          </td>
                          <td className="px-3 py-3 font-mono text-[11px] text-yellow-400/90" title={item.content_digest}>
                            {item.content_digest.slice(0, 12)}...
                          </td>
                          <td className="px-3 py-3 text-gray-400">
                            {item.byte_size} B
                          </td>
                          <td className="px-3 py-3">
                            {getIntegrityBadge(item.integrity_status)}
                          </td>
                          <td className="px-3 py-3">
                            {getValidationBadge(item.validation_status)}
                          </td>
                          <td className="px-3 py-3 text-right">
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleVerify(item.evidence_id);
                              }}
                              disabled={verifyingId === item.evidence_id}
                              className="px-2.5 py-1 text-xs rounded bg-gray-800 hover:bg-gray-700 text-indigo-300 border border-gray-700 transition-colors disabled:opacity-50"
                            >
                              {verifyingId === item.evidence_id ? 'Checking...' : 'Verify'}
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Right Inspection Drawer */}
          {selectedEvidence && (
            <div className="w-full md:w-96 border-t md:border-t-0 md:border-l border-gray-800 bg-gray-900/95 p-6 flex flex-col overflow-y-auto">
              <div className="flex items-start justify-between pb-3 border-b border-gray-800">
                <div>
                  <h3 className="font-bold text-white text-sm">{selectedEvidence.title}</h3>
                  <div className="text-xs font-mono text-indigo-400">{selectedEvidence.evidence_id}</div>
                </div>
                <button
                  onClick={() => setSelectedEvidence(null)}
                  className="text-gray-400 hover:text-white"
                >
                  ✕
                </button>
              </div>

              {/* Verification Callout Box */}
              <div className="my-4 bg-gray-950 p-3 rounded border border-gray-800">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs text-gray-400 font-medium">Cryptographic Integrity</span>
                  {getIntegrityBadge(selectedEvidence.integrity_status)}
                </div>
                <div className="text-[11px] font-mono text-gray-400 break-all mb-2">
                  <span className="text-gray-500">SHA-256:</span> {selectedEvidence.content_digest}
                </div>
                <button
                  onClick={() => handleVerify(selectedEvidence.evidence_id)}
                  disabled={verifyingId === selectedEvidence.evidence_id}
                  className="w-full py-1 text-xs font-medium rounded bg-indigo-600/80 hover:bg-indigo-600 text-white transition-colors disabled:opacity-50"
                >
                  {verifyingId === selectedEvidence.evidence_id ? 'Hashing Stored Bytes...' : 'Re-verify SHA-256 Hash'}
                </button>

                {verificationResult && (
                  <div className={`mt-2 p-2 rounded text-[11px] ${
                    verificationResult.result === 'VERIFIED'
                      ? 'bg-emerald-950/60 border border-emerald-800 text-emerald-200'
                      : 'bg-rose-950/60 border border-rose-800 text-rose-200'
                  }`}>
                    <strong>{verificationResult.result}:</strong> {verificationResult.message}
                  </div>
                )}
              </div>

              {/* Safe Preview */}
              <div className="mb-4">
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-semibold text-gray-300">Safe Preview</span>
                  {selectedEvidence.is_redacted && (
                    <span className="text-[10px] text-amber-400">Tokens Redacted</span>
                  )}
                </div>
                <div className="bg-black/70 border border-gray-800 rounded p-2.5 font-mono text-xs text-gray-300 max-h-48 overflow-y-auto whitespace-pre-wrap select-all">
                  {selectedEvidence.safe_preview || '[No text preview available]'}
                </div>
              </div>

              {/* Provenance Trail */}
              {selectedProvenance && (
                <div className="mb-4">
                  <span className="text-xs font-semibold text-gray-300 block mb-1">Provenance Chain</span>
                  <div className="bg-gray-950 border border-gray-800 rounded p-2 text-xs space-y-1">
                    <div><span className="text-gray-500">Category:</span> {selectedProvenance.provenance_category}</div>
                    <div><span className="text-gray-500">Source Tool:</span> {selectedProvenance.source_tool_name || 'N/A'} {selectedProvenance.source_tool_version ? `(v${selectedProvenance.source_tool_version})` : ''}</div>
                    <div><span className="text-gray-500">Capture Method:</span> {selectedProvenance.capture_method}</div>
                    <div><span className="text-gray-500">Captured At:</span> {selectedProvenance.captured_at}</div>
                    {selectedProvenance.transformations_applied?.length > 0 && (
                      <div><span className="text-gray-500">Transforms:</span> {selectedProvenance.transformations_applied.join(', ')}</div>
                    )}
                  </div>
                </div>
              )}

              {/* Connected Relationships */}
              <div>
                <span className="text-xs font-semibold text-gray-300 block mb-1">Entity Links ({selectedRelationships.length})</span>
                <div className="space-y-1.5">
                  {selectedRelationships.map((rel) => (
                    <div key={rel.edge_id} className="bg-gray-950 border border-gray-800 rounded p-2 text-xs flex items-center justify-between">
                      <div>
                        <div className="text-white font-mono">{rel.target_id}</div>
                        <div className="text-[10px] text-indigo-400">{rel.relationship_type}</div>
                      </div>
                      <span className="text-[10px] text-gray-500">{rel.target_type}</span>
                    </div>
                  ))}
                  {selectedRelationships.length === 0 && (
                    <div className="text-xs text-gray-500 italic">No connected entity edges.</div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Graph Visual Tab */}
      {activeTab === 'graph' && (
        <div className="flex-1 p-6 flex flex-col overflow-y-auto">
          {graphLoading ? (
            <div className="text-center py-12 text-gray-400 text-sm">Building relationship graph...</div>
          ) : graphData ? (
            <div>
              <div className="flex items-center justify-between mb-4">
                <h4 className="text-sm font-semibold text-white">
                  Investigation Topology: {graphData.total_nodes} nodes, {graphData.total_edges} relationship edges
                </h4>
                <button
                  onClick={loadGraph}
                  className="px-2.5 py-1 text-xs rounded bg-gray-800 hover:bg-gray-700 text-gray-300 border border-gray-700"
                >
                  Refresh Graph
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Node List */}
                <div className="border border-gray-800 rounded-lg p-4 bg-gray-900/60">
                  <h5 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Graph Entities</h5>
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {graphData.nodes.map(node => (
                      <div key={node.node_id} className="p-2 rounded bg-gray-950 border border-gray-800 flex items-center justify-between text-xs">
                        <div>
                          <span className="font-mono text-white">{node.node_id}</span>
                          <span className="text-gray-400 ml-2">({node.label})</span>
                        </div>
                        <span className="px-1.5 py-0.5 rounded text-[10px] bg-indigo-950 text-indigo-300 border border-indigo-800">
                          {node.node_type}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Edge List */}
                <div className="border border-gray-800 rounded-lg p-4 bg-gray-900/60">
                  <h5 className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-3">Directional Edges</h5>
                  <div className="space-y-2 max-h-96 overflow-y-auto">
                    {graphData.edges.map(edge => (
                      <div key={edge.edge_id} className="p-2 rounded bg-gray-950 border border-gray-800 text-xs">
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-mono text-indigo-300">{edge.source}</span>
                          <span className="font-semibold text-purple-400 text-[11px]">{edge.type}</span>
                          <span className="font-mono text-amber-300">{edge.target}</span>
                        </div>
                        {edge.rationale && (
                          <div className="text-[11px] text-gray-500 italic">{edge.rationale}</div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="text-center py-12 text-gray-500 text-sm">No graph data available.</div>
          )}
        </div>
      )}

      {/* Capture Evidence Modal */}
      {showCaptureModal && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-lg max-w-lg w-full p-6 shadow-2xl">
            <h3 className="text-base font-bold text-white mb-3">Capture New Evidence Artifact</h3>
            <form onSubmit={handleCaptureSubmit} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Artifact Title</label>
                <input
                  type="text"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Authenticated Reflection HTTP Trace"
                  className="w-full bg-gray-950 border border-gray-800 rounded px-3 py-1.5 text-xs text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Summary</label>
                <input
                  type="text"
                  value={newSummary}
                  onChange={(e) => setNewSummary(e.target.value)}
                  placeholder="Sanitized overview of observation"
                  className="w-full bg-gray-950 border border-gray-800 rounded px-3 py-1.5 text-xs text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-gray-300 mb-1">Evidence Type</label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value)}
                    className="w-full bg-gray-950 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-indigo-500"
                  >
                    <option value="HTTP_REQUEST_RESPONSE">HTTP Request / Response</option>
                    <option value="VULNERABILITY_VALIDATION">Validation Probe</option>
                    <option value="TOOL_STRUCTURED_OUTPUT">Tool Structured Output</option>
                    <option value="CONFIGURATION_OBSERVATION">Configuration Observation</option>
                    <option value="USER_ANNOTATION">User Annotation</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-300 mb-1">Validation Stance</label>
                  <select
                    value={newValidationStatus}
                    onChange={(e) => setNewValidationStatus(e.target.value)}
                    className="w-full bg-gray-950 border border-gray-800 rounded px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-indigo-500"
                  >
                    <option value="UNASSESSED">Unassessed</option>
                    <option value="SUPPORTING">Supporting Finding</option>
                    <option value="CONTRADICTING">Contradicting Finding</option>
                    <option value="INCONCLUSIVE">Inconclusive</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-gray-300 mb-1">Raw Content / Output</label>
                <textarea
                  required
                  rows={5}
                  value={newContent}
                  onChange={(e) => setNewContent(e.target.value)}
                  placeholder="Paste raw HTTP headers/body, tool output JSON, or validation notes..."
                  className="w-full bg-gray-950 border border-gray-800 rounded p-2.5 text-xs font-mono text-gray-200 focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex items-center gap-2 pt-1">
                <input
                  type="checkbox"
                  id="sanitizeToggle"
                  checked={newSanitize}
                  onChange={(e) => setNewSanitize(e.target.checked)}
                  className="rounded border-gray-800 text-indigo-600 focus:ring-0"
                />
                <label htmlFor="sanitizeToggle" className="text-xs text-gray-300">
                  Automatically scrub bearer tokens, cookies, and private keys prior to storage
                </label>
              </div>

              <div className="flex justify-end gap-2 pt-4 border-t border-gray-800">
                <button
                  type="button"
                  onClick={() => setShowCaptureModal(false)}
                  className="px-3 py-1.5 text-xs rounded bg-gray-800 hover:bg-gray-700 text-gray-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 text-xs font-medium rounded bg-indigo-600 hover:bg-indigo-500 text-white"
                >
                  Save & Hash Artifact
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Storage Audit Modal */}
      {showStorageAudit && storageAuditData && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-lg max-w-lg w-full p-6 shadow-2xl">
            <h3 className="text-base font-bold text-white mb-2">Evidence Repository Storage Audit</h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between py-1 border-b border-gray-800">
                <span className="text-gray-400">Storage Health:</span>
                <span className="font-bold text-emerald-400">{storageAuditData.status}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-800">
                <span className="text-gray-400">Total Registered Evidence:</span>
                <span className="text-white">{storageAuditData.total_evidence_records}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-800">
                <span className="text-gray-400">Files on Disk:</span>
                <span className="text-white">{storageAuditData.total_files_on_disk} ({storageAuditData.total_disk_bytes} bytes)</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-800">
                <span className="text-gray-400">Healthy Artifacts:</span>
                <span className="text-emerald-300">{storageAuditData.healthy_count}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-800">
                <span className="text-gray-400">Orphaned Disk Files:</span>
                <span className="text-amber-300">{storageAuditData.orphaned_file_count}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-800">
                <span className="text-gray-400">Missing Files:</span>
                <span className="text-rose-300">{storageAuditData.missing_file_count}</span>
              </div>
            </div>

            {storageAuditData.recommendations?.length > 0 && (
              <div className="mt-4 p-3 bg-gray-950 border border-gray-800 rounded">
                <h5 className="text-xs font-semibold text-gray-300 mb-1">Recommendations</h5>
                <ul className="text-[11px] text-gray-400 list-disc list-inside space-y-1">
                  {storageAuditData.recommendations.map((rec, i) => (
                    <li key={i}>{rec}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex justify-end pt-4 border-t border-gray-800 mt-4">
              <button
                onClick={() => setShowStorageAudit(false)}
                className="px-3 py-1.5 text-xs rounded bg-gray-800 hover:bg-gray-700 text-gray-300"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Export Attestation Modal */}
      {showExportModal && exportData && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-gray-900 border border-gray-800 rounded-lg max-w-2xl w-full p-6 shadow-2xl flex flex-col max-h-[80vh]">
            <h3 className="text-base font-bold text-white mb-2">Evidence Attestation Export</h3>
            <p className="text-xs text-gray-400 mb-3">
              Cryptographically verifiable evidence manifest with SHA-256 hashes for research report inclusion.
            </p>
            <div className="flex-1 bg-black/80 border border-gray-800 rounded p-3 overflow-y-auto font-mono text-xs text-gray-300 whitespace-pre-wrap select-all">
              {exportData.content}
            </div>
            <div className="flex justify-between items-center pt-4 border-t border-gray-800 mt-4">
              <span className="text-[11px] text-gray-500">Format: {exportData.format.toUpperCase()}</span>
              <button
                onClick={() => setShowExportModal(false)}
                className="px-3 py-1.5 text-xs rounded bg-indigo-600 hover:bg-indigo-500 text-white"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
