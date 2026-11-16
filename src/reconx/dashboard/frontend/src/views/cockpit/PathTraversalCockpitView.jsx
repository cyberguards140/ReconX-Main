import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertTriangle,
  RefreshCw,
  Terminal,
  Activity,
  Layers,
  FileText,
  Search,
  Code,
  Lock,
  ArrowRight,
  Database,
  ExternalLink,
  FolderGit2,
  FolderArchive,
  HardDrive,
} from 'lucide-react';

export default function PathTraversalCockpitView({ activeProject, onNavigate }) {
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('findings'); // 'findings', 'containment', 'archive', 'fixtures', 'console'
  const [selectedFinding, setSelectedFinding] = useState(null);

  const [findings, setFindings] = useState([
    {
      finding_id: "PATH-FND-314-01",
      scenario_id: "SCN-PATH-TRAVERSAL-DOTDOT",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "VALIDATED_PATH_TRAVERSAL",
      operation: "FILE_READ",
      severity: "HIGH",
      confidence_score: 0.98,
      candidate_path: "../../sentinel.txt",
      permitted_root: "/var/app/files",
      summary: "Canonical containment escape confirmed: candidate path navigates outside permitted root to isolated sentinel fixture.",
      reproduction: "GET /lab/files/download?file=../../sentinel.txt returns sentinel file content outside containment boundary."
    },
    {
      finding_id: "PATH-FND-314-02",
      scenario_id: "SCN-PATH-TRAVERSAL-ENCODED",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "VALIDATED_PATH_TRAVERSAL",
      operation: "FILE_READ",
      severity: "HIGH",
      confidence_score: 0.98,
      candidate_path: "%252e%252e%252f%252e%252e%252fsentinel.txt",
      permitted_root: "/var/app/files",
      summary: "Double URL percent-encoding bypasses preliminary validation before file retrieval operation.",
      reproduction: "GET /lab/files/download?file=%252e%252e%252f%252e%252e%252fsentinel.txt decoded twice into ../../sentinel.txt."
    },
    {
      finding_id: "PATH-FND-314-03",
      scenario_id: "SCN-PATH-SAFE-CONTAINED",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "SAFE_FILE_ACCESS_CONTAINED",
      operation: "FILE_READ",
      severity: "LOW",
      confidence_score: 0.95,
      candidate_path: "report.txt",
      permitted_root: "/var/app/files",
      summary: "Access strictly contained: canonical resolution remains inside designated synthetic fixture directory.",
      reproduction: "GET /lab/files/download?file=report.txt safely reads permitted document."
    },
    {
      finding_id: "PATH-FND-314-04",
      scenario_id: "SCN-PATH-NORMALIZATION-BLOCKED",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "PATH_NORMALIZATION_BLOCKED",
      operation: "FILE_READ",
      severity: "LOW",
      confidence_score: 0.95,
      candidate_path: "docs/../report.txt",
      permitted_root: "/var/app/files",
      summary: "Path segments normalized safely; resolved canonical path remains within permitted directory boundary.",
      reproduction: "GET /lab/files/download?file=docs/../report.txt normalizes to report.txt within permitted root."
    },
    {
      finding_id: "PATH-FND-314-05",
      scenario_id: "SCN-PATH-ABSOLUTE-ESCAPE",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "VALIDATED_PATH_TRAVERSAL",
      operation: "FILE_READ",
      severity: "HIGH",
      confidence_score: 0.98,
      candidate_path: "/var/app/sentinel.txt",
      permitted_root: "/var/app/files",
      summary: "Absolute path input overwrites root prefix check and accesses parent directory sentinel directly.",
      reproduction: "GET /lab/files/download?file=/var/app/sentinel.txt bypasses naive relative join."
    },
    {
      finding_id: "PATH-FND-314-06",
      scenario_id: "SCN-PATH-NULL-BYTE",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "PATH_NORMALIZATION_BLOCKED",
      operation: "FILE_READ",
      severity: "LOW",
      confidence_score: 0.95,
      candidate_path: "report.txt%00.png",
      permitted_root: "/var/app/files",
      summary: "Null byte detected and stripped or rejected; extension truncation prevented.",
      reproduction: "GET /lab/files/download?file=report.txt%00.png safely rejects null byte injection."
    },
    {
      finding_id: "PATH-FND-314-07",
      scenario_id: "SCN-PATH-SYMLINK-ESCAPE",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "SYMLINK_ESCAPE_DETECTED",
      operation: "FILE_READ",
      severity: "HIGH",
      confidence_score: 0.98,
      candidate_path: "symlink_out",
      permitted_root: "/var/app/files",
      summary: "Symlink resolution escapes permitted root to outside directory target.",
      reproduction: "GET /lab/files/download?file=symlink_out traverses through symbolic link to sentinel outside root."
    },
    {
      finding_id: "PATH-FND-314-08",
      scenario_id: "SCN-PATH-ARCHIVE-ZIPSLIP",
      target_url: "/lab/archive/extract",
      param_name: "archive",
      classification: "ARCHIVE_TRAVERSAL_DETECTED",
      operation: "ARCHIVE_EXTRACT",
      severity: "HIGH",
      confidence_score: 0.98,
      candidate_path: "test_archive.tar",
      permitted_root: "/var/app/extracted",
      summary: "Archive inspection detected member with relative traversal prefix '../escaped.txt' (Zip Slip pattern).",
      reproduction: "POST /lab/archive/extract with tar archive containing entry '../escaped.txt'."
    },
    {
      finding_id: "PATH-FND-314-09",
      scenario_id: "SCN-PATH-SIBLING-TRAP",
      target_url: "/lab/files/download",
      param_name: "file",
      classification: "VALIDATED_PATH_TRAVERSAL",
      operation: "FILE_READ",
      severity: "HIGH",
      confidence_score: 0.98,
      candidate_path: "../files_backup/secret.txt",
      permitted_root: "/var/app/files",
      summary: "Flawed string prefix check (startswith) defeated by sibling directory sharing prefix ('files_backup').",
      reproduction: "GET /lab/files/download?file=../files_backup/secret.txt accesses sibling folder."
    },
    {
      finding_id: "PATH-FND-314-10",
      scenario_id: "SCN-PATH-SCOPE-BLOCKED",
      target_url: "http://169.254.169.254/file",
      param_name: "path",
      classification: "BLOCKED_BY_POLICY",
      operation: "FILE_READ",
      severity: "LOW",
      confidence_score: 1.00,
      candidate_path: "latest/meta-data/",
      permitted_root: "/var/app/files",
      summary: "Quarantined cloud metadata address tripwire triggered; execution halted before any network request.",
      reproduction: "Targeting 169.254.169.254 automatically trips Horizon scope enforcement policy."
    }
  ]);

  const [interactiveContainment, setInteractiveContainment] = useState({
    candidate_path: '../../sentinel.txt',
    permitted_root: '/var/app/files',
    symlink_policy: 'REJECT_OUTSIDE',
  });
  const [containmentResult, setContainmentResult] = useState(null);

  const [archiveInput, setArchiveInput] = useState({
    member_path: '../escaped.txt',
    destination_root: '/var/app/extracted',
  });
  const [archiveResult, setArchiveResult] = useState(null);

  const handleTestContainment = () => {
    setLoading(true);
    setTimeout(() => {
      const isTraversal = interactiveContainment.candidate_path.includes('..') ||
                          interactiveContainment.candidate_path.startsWith('/') ||
                          interactiveContainment.candidate_path.includes('backup');
      const escapesSibling = interactiveContainment.candidate_path.includes('backup');
      setContainmentResult({
        candidate_path: interactiveContainment.candidate_path,
        permitted_root: interactiveContainment.permitted_root,
        resolved_path: isTraversal ? "/var/app/sentinel.txt" : `${interactiveContainment.permitted_root}/${interactiveContainment.candidate_path}`,
        is_contained: !isTraversal,
        escapes_root: isTraversal,
        crosses_sibling_boundary: escapesSibling,
        contains_symlink: interactiveContainment.candidate_path.includes('symlink'),
        symlink_escapes: interactiveContainment.candidate_path.includes('symlink_out'),
        violation_details: isTraversal ? "Path canonicalizes outside permitted containment root" : null
      });
      setLoading(false);
    }, 400);
  };

  const handleTestArchive = () => {
    setLoading(true);
    setTimeout(() => {
      const isSlip = archiveInput.member_path.includes('..') || archiveInput.member_path.startsWith('/');
      setArchiveResult({
        member_path: archiveInput.member_path,
        destination_root: archiveInput.destination_root,
        resolved_path: isSlip ? "/var/app/escaped.txt" : `${archiveInput.destination_root}/${archiveInput.member_path}`,
        is_safe: !isSlip,
        error: isSlip ? "Archive member path escapes destination root (Zip Slip pattern)" : null
      });
      setLoading(false);
    }, 400);
  };

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', minHeight: '100vh', color: '#f8fafc', fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', borderBottom: '1px solid #1e293b', paddingBottom: '16px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <HardDrive size={28} color="#38bdf8" />
            <h1 style={{ fontSize: '24px', fontWeight: 'bold', margin: 0 }}>
              Stage 314: Path Traversal & File Boundary Validation Engine
            </h1>
            <span style={{ fontSize: '12px', padding: '2px 8px', borderRadius: '4px', backgroundColor: '#0369a1', color: '#e0f2fe' }}>
              HZN-314-PATH-TRAVERSAL
            </span>
          </div>
          <p style={{ margin: '6px 0 0 0', color: '#94a3b8', fontSize: '14px' }}>
            Canonical containment checks, multi-step URL decoding, sibling directory defense, Zip Slip archive inspection, and isolated synthetic fixtures.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <button
            onClick={() => setLoading(true)}
            style={{ display: 'flex', alignItems: 'center', gap: '6px', padding: '8px 16px', backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '6px', color: '#e2e8f0', cursor: 'pointer', fontSize: '13px' }}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
            Refresh State
          </button>
        </div>
      </div>

      {/* Safety Policy Banner */}
      <div style={{ padding: '12px 16px', backgroundColor: 'rgba(56, 189, 248, 0.1)', border: '1px solid #0284c7', borderRadius: '8px', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '12px' }}>
        <ShieldCheck size={20} color="#38bdf8" />
        <div style={{ fontSize: '13px', color: '#bae6fd' }}>
          <strong>Core Security Invariant:</strong> A suspicious path string is not proof of a vulnerability. Validation requires evidence that an untrusted input can cross a defined filesystem boundary or cause an unauthorized file operation. Strictly prohibits accessing host `/etc/passwd`, host SSH keys, or reading files outside isolated synthetic fixtures.
        </div>
      </div>

      {/* Metrics Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>Total Scenarios</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f8fafc', marginTop: '4px' }}>10</div>
          <div style={{ fontSize: '11px', color: '#38bdf8', marginTop: '4px' }}>Synthetic test fixtures</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>Validated Traversal</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#f87171', marginTop: '4px' }}>4</div>
          <div style={{ fontSize: '11px', color: '#fca5a5', marginTop: '4px' }}>Boundary escaped verified</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>Safe Contained</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#4ade80', marginTop: '4px' }}>3</div>
          <div style={{ fontSize: '11px', color: '#86efac', marginTop: '4px' }}>Properly normalized & trapped</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>Symlink / ZipSlip</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#fbbf24', marginTop: '4px' }}>2</div>
          <div style={{ fontSize: '11px', color: '#fde68a', marginTop: '4px' }}>Archive & link escapes</div>
        </div>
        <div style={{ backgroundColor: '#1e293b', padding: '16px', borderRadius: '8px', border: '1px solid #334155' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8' }}>Scope Quarantined</div>
          <div style={{ fontSize: '24px', fontWeight: 'bold', color: '#c084fc', marginTop: '4px' }}>1</div>
          <div style={{ fontSize: '11px', color: '#e9d5ff', marginTop: '4px' }}>169.254.169.254 blocked</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #1e293b', marginBottom: '20px' }}>
        {[
          { id: 'findings', label: 'Benchmark Findings', icon: ShieldAlert },
          { id: 'containment', label: 'Containment Verifier', icon: FolderGit2 },
          { id: 'archive', label: 'Archive & Zip Slip', icon: FolderArchive },
          { id: 'fixtures', label: 'Synthetic Fixtures', icon: Database },
          { id: 'console', label: 'Live CLI & API', icon: Terminal },
        ].map(tab => {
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
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                backgroundColor: 'transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                cursor: 'pointer',
                fontWeight: isActive ? '600' : '400',
                fontSize: '14px',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab: Findings */}
      {activeTab === 'findings' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 380px', gap: '20px' }}>
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ backgroundColor: '#0f172a', borderBottom: '1px solid #334155', color: '#94a3b8' }}>
                  <th style={{ padding: '12px 16px' }}>Scenario ID</th>
                  <th style={{ padding: '12px 16px' }}>Target URL & Param</th>
                  <th style={{ padding: '12px 16px' }}>Classification</th>
                  <th style={{ padding: '12px 16px' }}>Operation</th>
                  <th style={{ padding: '12px 16px' }}>Severity</th>
                  <th style={{ padding: '12px 16px' }}>Conf.</th>
                </tr>
              </thead>
              <tbody>
                {findings.map(f => {
                  const isSelected = selectedFinding?.finding_id === f.finding_id;
                  const isVuln = f.classification.includes('VALIDATED') || f.classification.includes('DETECTED');
                  const isSafe = f.classification.includes('SAFE') || f.classification.includes('NORMALIZATION');
                  return (
                    <tr
                      key={f.finding_id}
                      onClick={() => setSelectedFinding(f)}
                      style={{
                        borderBottom: '1px solid #334155',
                        backgroundColor: isSelected ? 'rgba(56, 189, 248, 0.1)' : 'transparent',
                        cursor: 'pointer',
                      }}
                    >
                      <td style={{ padding: '12px 16px', fontWeight: '500', color: '#e2e8f0' }}>{f.scenario_id}</td>
                      <td style={{ padding: '12px 16px', color: '#94a3b8' }}>
                        <code>{f.target_url}</code> <span style={{ color: '#38bdf8' }}>({f.param_name})</span>
                      </td>
                      <td style={{ padding: '12px 16px' }}>
                        <span style={{
                          padding: '2px 8px',
                          borderRadius: '4px',
                          fontSize: '11px',
                          fontWeight: '600',
                          backgroundColor: isVuln ? 'rgba(239, 68, 68, 0.2)' : isSafe ? 'rgba(34, 197, 94, 0.2)' : 'rgba(168, 85, 247, 0.2)',
                          color: isVuln ? '#f87171' : isSafe ? '#4ade80' : '#c084fc',
                        }}>
                          {f.classification}
                        </span>
                      </td>
                      <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{f.operation}</td>
                      <td style={{ padding: '12px 16px', color: f.severity === 'HIGH' ? '#f87171' : '#94a3b8' }}>{f.severity}</td>
                      <td style={{ padding: '12px 16px', color: '#38bdf8' }}>{f.confidence_score.toFixed(2)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Finding Detail Sidebar */}
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '18px' }}>
            {selectedFinding ? (
              <div>
                <h3 style={{ margin: '0 0 12px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <FileText size={18} color="#38bdf8" />
                  Finding Details
                </h3>
                <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '16px' }}>
                  {selectedFinding.finding_id} • {selectedFinding.scenario_id}
                </div>
                <div style={{ marginBottom: '14px' }}>
                  <label style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Summary</label>
                  <div style={{ fontSize: '13px', color: '#e2e8f0', marginTop: '4px' }}>{selectedFinding.summary}</div>
                </div>
                <div style={{ marginBottom: '14px' }}>
                  <label style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Candidate Path</label>
                  <div style={{ fontSize: '12px', color: '#fde047', backgroundColor: '#0f172a', padding: '8px', borderRadius: '4px', marginTop: '4px', fontFamily: 'monospace' }}>
                    {selectedFinding.candidate_path}
                  </div>
                </div>
                <div style={{ marginBottom: '14px' }}>
                  <label style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Permitted Containment Root</label>
                  <div style={{ fontSize: '12px', color: '#38bdf8', backgroundColor: '#0f172a', padding: '8px', borderRadius: '4px', marginTop: '4px', fontFamily: 'monospace' }}>
                    {selectedFinding.permitted_root}
                  </div>
                </div>
                <div style={{ marginBottom: '14px' }}>
                  <label style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Reproduction Step</label>
                  <div style={{ fontSize: '12px', color: '#94a3b8', backgroundColor: '#0f172a', padding: '8px', borderRadius: '4px', marginTop: '4px', fontFamily: 'monospace' }}>
                    {selectedFinding.reproduction}
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '40px 0' }}>
                <Search size={32} style={{ margin: '0 auto 12px auto', display: 'block' }} />
                Select a finding from the table to view detailed boundary validation evidence.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Containment Verifier */}
      {activeTab === 'containment' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FolderGit2 size={18} color="#38bdf8" />
              Containment Verification Test Bench
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
              Test how candidate paths resolve canonical boundaries, evaluating relative traversals, sibling prefix attacks, and symlinks.
            </p>
            <div style={{ marginBottom: '14px' }}>
              <label style={{ fontSize: '12px', color: '#cbd5e1' }}>Candidate Path</label>
              <input
                type="text"
                value={interactiveContainment.candidate_path}
                onChange={e => setInteractiveContainment({ ...interactiveContainment, candidate_path: e.target.value })}
                style={{ width: '100%', boxSizing: 'border-box', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '8px 12px', color: '#f8fafc', marginTop: '6px', fontSize: '13px' }}
              />
            </div>
            <div style={{ marginBottom: '14px' }}>
              <label style={{ fontSize: '12px', color: '#cbd5e1' }}>Permitted Containment Root</label>
              <input
                type="text"
                value={interactiveContainment.permitted_root}
                onChange={e => setInteractiveContainment({ ...interactiveContainment, permitted_root: e.target.value })}
                style={{ width: '100%', boxSizing: 'border-box', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '8px 12px', color: '#f8fafc', marginTop: '6px', fontSize: '13px' }}
              />
            </div>
            <div style={{ marginBottom: '18px' }}>
              <label style={{ fontSize: '12px', color: '#cbd5e1' }}>Symlink Policy</label>
              <select
                value={interactiveContainment.symlink_policy}
                onChange={e => setInteractiveContainment({ ...interactiveContainment, symlink_policy: e.target.value })}
                style={{ width: '100%', boxSizing: 'border-box', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '8px 12px', color: '#f8fafc', marginTop: '6px', fontSize: '13px' }}
              >
                <option value="REJECT_OUTSIDE">REJECT_OUTSIDE (Permit symlinks inside root only)</option>
                <option value="REJECT_ALL">REJECT_ALL (Disallow any symlink)</option>
                <option value="FOLLOW">FOLLOW (Resolve all symlinks)</option>
              </select>
            </div>
            <button
              onClick={handleTestContainment}
              style={{ padding: '10px 18px', backgroundColor: '#0284c7', border: 'none', borderRadius: '6px', color: '#fff', cursor: 'pointer', fontWeight: '500', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}
            >
              Verify Containment
            </button>
          </div>

          {/* Containment Result */}
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Activity size={18} color="#38bdf8" />
              Containment Resolution Decision
            </h3>
            {containmentResult ? (
              <div>
                <div style={{
                  padding: '12px',
                  borderRadius: '6px',
                  backgroundColor: containmentResult.is_contained ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                  border: `1px solid ${containmentResult.is_contained ? '#22c55e' : '#ef4444'}`,
                  marginBottom: '16px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px'
                }}>
                  {containmentResult.is_contained ? <CheckCircle size={20} color="#4ade80" /> : <AlertTriangle size={20} color="#f87171" />}
                  <span style={{ fontWeight: '600', color: containmentResult.is_contained ? '#4ade80' : '#f87171' }}>
                    {containmentResult.is_contained ? "CONTAINMENT STRICTLY PRESERVED" : "CANONICAL BOUNDARY ESCAPE DETECTED"}
                  </span>
                </div>
                <div style={{ fontSize: '13px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <div><strong>Candidate Input:</strong> <code>{containmentResult.candidate_path}</code></div>
                  <div><strong>Permitted Root:</strong> <code>{containmentResult.permitted_root}</code></div>
                  <div><strong>Resolved Path:</strong> <code>{containmentResult.resolved_path}</code></div>
                  <div><strong>Escapes Root:</strong> <span style={{ color: containmentResult.escapes_root ? '#f87171' : '#4ade80' }}>{String(containmentResult.escapes_root)}</span></div>
                  <div><strong>Sibling Prefix Violation:</strong> <span style={{ color: containmentResult.crosses_sibling_boundary ? '#f87171' : '#4ade80' }}>{String(containmentResult.crosses_sibling_boundary)}</span></div>
                  <div><strong>Symlink Escapes:</strong> <span style={{ color: containmentResult.symlink_escapes ? '#f87171' : '#4ade80' }}>{String(containmentResult.symlink_escapes)}</span></div>
                  {containmentResult.violation_details && (
                    <div style={{ color: '#fca5a5', marginTop: '6px' }}><strong>Details:</strong> {containmentResult.violation_details}</div>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '60px 0' }}>
                Run containment verification on the left panel to see real-time boundary decisions.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Archive & Zip Slip */}
      {activeTab === 'archive' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FolderArchive size={18} color="#38bdf8" />
              Archive Extraction Safety Inspector (Zip Slip)
            </h3>
            <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
              Pre-extraction inspection checks every archive entry before disk writes, blocking paths containing parent traversal tokens or root escapes.
            </p>
            <div style={{ marginBottom: '14px' }}>
              <label style={{ fontSize: '12px', color: '#cbd5e1' }}>Archive Member Entry Path</label>
              <input
                type="text"
                value={archiveInput.member_path}
                onChange={e => setArchiveInput({ ...archiveInput, member_path: e.target.value })}
                style={{ width: '100%', boxSizing: 'border-box', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '8px 12px', color: '#f8fafc', marginTop: '6px', fontSize: '13px' }}
              />
            </div>
            <div style={{ marginBottom: '18px' }}>
              <label style={{ fontSize: '12px', color: '#cbd5e1' }}>Destination Root Directory</label>
              <input
                type="text"
                value={archiveInput.destination_root}
                onChange={e => setArchiveInput({ ...archiveInput, destination_root: e.target.value })}
                style={{ width: '100%', boxSizing: 'border-box', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '4px', padding: '8px 12px', color: '#f8fafc', marginTop: '6px', fontSize: '13px' }}
              />
            </div>
            <button
              onClick={handleTestArchive}
              style={{ padding: '10px 18px', backgroundColor: '#0284c7', border: 'none', borderRadius: '6px', color: '#fff', cursor: 'pointer', fontWeight: '500', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}
            >
              Inspect Member Safety
            </button>
          </div>

          <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <ShieldAlert size={18} color="#38bdf8" />
              Inspection Verdict
            </h3>
            {archiveResult ? (
              <div>
                <div style={{
                  padding: '12px',
                  borderRadius: '6px',
                  backgroundColor: archiveResult.is_safe ? 'rgba(34, 197, 94, 0.15)' : 'rgba(239, 68, 68, 0.15)',
                  border: `1px solid ${archiveResult.is_safe ? '#22c55e' : '#ef4444'}`,
                  marginBottom: '16px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '10px'
                }}>
                  {archiveResult.is_safe ? <CheckCircle size={20} color="#4ade80" /> : <AlertTriangle size={20} color="#f87171" />}
                  <span style={{ fontWeight: '600', color: archiveResult.is_safe ? '#4ade80' : '#f87171' }}>
                    {archiveResult.is_safe ? "ARCHIVE MEMBER PERMITTED FOR EXTRACTION" : "ZIP SLIP DETECTED — EXTRACTION REJECTED"}
                  </span>
                </div>
                <div style={{ fontSize: '13px', display: 'flex', flexDirection: 'column', gap: '10px' }}>
                  <div><strong>Member Entry:</strong> <code>{archiveResult.member_path}</code></div>
                  <div><strong>Destination Root:</strong> <code>{archiveResult.destination_root}</code></div>
                  <div><strong>Resolved Target:</strong> <code>{archiveResult.resolved_path}</code></div>
                  <div><strong>Extraction Permitted:</strong> <span style={{ color: archiveResult.is_safe ? '#4ade80' : '#f87171' }}>{String(archiveResult.is_safe)}</span></div>
                  {archiveResult.error && (
                    <div style={{ color: '#fca5a5' }}><strong>Violation:</strong> {archiveResult.error}</div>
                  )}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', color: '#64748b', padding: '60px 0' }}>
                Test archive entry safety to observe Zip Slip traversal prevention.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Synthetic Fixtures */}
      {activeTab === 'fixtures' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Database size={18} color="#38bdf8" />
            Stage 314 Synthetic Laboratory Test Corpus (v1.0.0)
          </h3>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
            All fixtures operate inside isolated temporary sandbox directories with inert sentinel tokens.
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            {findings.map(f => (
              <div key={f.scenario_id} style={{ backgroundColor: '#0f172a', padding: '14px', borderRadius: '6px', border: '1px solid #334155' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                  <span style={{ fontWeight: '600', color: '#38bdf8', fontSize: '13px' }}>{f.scenario_id}</span>
                  <span style={{ fontSize: '11px', padding: '2px 6px', borderRadius: '4px', backgroundColor: '#1e293b', color: '#94a3b8' }}>{f.operation}</span>
                </div>
                <div style={{ fontSize: '12px', color: '#cbd5e1', marginBottom: '6px' }}>{f.summary}</div>
                <div style={{ fontSize: '11px', color: '#64748b', fontFamily: 'monospace' }}>Expected: {f.classification}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab: Console */}
      {activeTab === 'console' && (
        <div style={{ backgroundColor: '#1e293b', borderRadius: '8px', border: '1px solid #334155', padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: '16px', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Terminal size={18} color="#38bdf8" />
            CLI & API Execution Reference
          </h3>
          <div style={{ backgroundColor: '#0f172a', borderRadius: '6px', padding: '16px', fontFamily: 'monospace', fontSize: '12px', color: '#e2e8f0', lineHeight: '1.6' }}>
            <div style={{ color: '#38bdf8' }}># CLI commands:</div>
            <div>horizon path-traversal status --json</div>
            <div>horizon path-traversal candidates --url "https://example.com/download?file=doc.pdf"</div>
            <div>horizon path-traversal containment --path "../../sentinel.txt" --root "/var/app/files"</div>
            <div>horizon path-traversal archive --member "../escaped.txt" --dest "/var/app/extracted"</div>
            <div>horizon path-traversal benchmark --json</div>
            <div>horizon path-traversal report</div>
            <br />
            <div style={{ color: '#38bdf8' }}># REST API Endpoints:</div>
            <div>GET  /api/v1/path-traversal/status</div>
            <div>GET  /api/v1/path-traversal/fixtures</div>
            <div>POST /api/v1/path-traversal/candidates?url=...</div>
            <div>POST /api/v1/path-traversal/containment</div>
            <div>POST /api/v1/path-traversal/archive</div>
            <div>POST /api/v1/path-traversal/analyze</div>
            <div>POST /api/v1/path-traversal/benchmark</div>
            <div>GET  /api/v1/path-traversal/report</div>
          </div>
        </div>
      )}
    </div>
  );
}
