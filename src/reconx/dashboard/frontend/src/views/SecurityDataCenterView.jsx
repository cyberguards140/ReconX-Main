import React, { useState, useEffect } from 'react';
import {
  Database,
  Search,
  FileCheck,
  Shield,
  Layers,
  GitCommit,
  Camera,
  History,
  Trash2,
  Download,
  AlertTriangle,
  Lock,
  CheckCircle2,
  RefreshCw,
  ExternalLink,
  Tag,
  Key,
  Calendar,
  Filter,
} from 'lucide-react';

function Badge({ children, variant = 'neutral' }) {
  const styles = {
    neutral: { background: 'rgba(255, 255, 255, 0.08)', color: '#94a3b8' },
    success: { background: 'rgba(16, 185, 129, 0.15)', color: '#10b981' },
    warning: { background: 'rgba(234, 179, 8, 0.15)', color: '#eab308' },
    error: { background: 'rgba(239, 68, 68, 0.15)', color: '#ef4444' },
    info: { background: 'rgba(59, 130, 246, 0.15)', color: '#3b82f6' },
    purple: { background: 'rgba(168, 85, 247, 0.15)', color: '#c084fc' },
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

export default function SecurityDataCenterView({ activeProject }) {
  const [activeTab, setActiveTab] = useState('search');
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [selectedItem, setSelectedItem] = useState(null);

  // Mock telemetry data
  const [metrics, setMetrics] = useState({
    observations_total: 12480,
    artifacts_total: 3840,
    evidence_records_total: 940,
    storage_bytes_total: 142850000,
    snapshots_total: 14,
    change_events_total: 38,
    retention_policies_total: 4,
    active_holds_total: 2,
    export_jobs_total: 19,
  });

  // Sample data collections
  const observations = [
    { id: 'obs-8812', type: 'HTTP', target: 'api.horizon.corp/v1/auth', source: 'fuzz_worker_1', freshness: 'CURRENT', classification: 'SENSITIVE', hash: 'a4f91c...8812', time: '5m ago' },
    { id: 'obs-8813', type: 'ENDPOINT', target: 'api.horizon.corp/v1/users', source: 'crawler_worker', freshness: 'CURRENT', classification: 'INTERNAL', hash: 'c7b20e...9931', time: '12m ago' },
    { id: 'obs-8814', type: 'TLS', target: 'horizon.corp:443', source: 'recon_worker', freshness: 'AGING', classification: 'PUBLIC', hash: '12ef44...7721', time: '8d ago' },
    { id: 'obs-8815', type: 'BEHAVIOR', target: 'graphql.horizon.corp', source: 'research_engine', freshness: 'CURRENT', classification: 'SECURITY_SENSITIVE', hash: 'd991aa...4401', time: '20m ago' },
  ];

  const evidenceItems = [
    { id: 'evi-101', type: 'HTTP_TRANSACTION', title: 'BOLA Exploit Confirmation', target: '/api/v1/users/admin', confidence: 'CONFIRMED', classification: 'RESTRICTED', hash: '99fb21...33a0', artifact: 'art-882' },
    { id: 'evi-102', type: 'GRAPHQL_INTROSPECTION', title: 'Full Schema Disclosure', target: '/graphql', confidence: 'HIGH', classification: 'SECURITY_SENSITIVE', hash: '10ac55...9912', artifact: 'art-883' },
    { id: 'evi-103', type: 'HEADER_INJECTION', title: 'Cache Key Manipulation Proof', target: '/static/bundle.js', confidence: 'HIGH', classification: 'SECURITY_SENSITIVE', hash: '55df88...2219', artifact: 'art-884' },
  ];

  const artifacts = [
    { id: 'art-882', type: 'HTTP_RESPONSE', mime: 'application/json', size: '14.2 KB', classification: 'RESTRICTED', hash: '3e120f...9911', time: '1h ago', verified: true },
    { id: 'art-883', type: 'RAW_JSON', mime: 'application/json', size: '1.4 MB', classification: 'SECURITY_SENSITIVE', hash: '88de44...1122', time: '2h ago', verified: true },
    { id: 'art-884', type: 'SCREENSHOT', mime: 'image/png', size: '380 KB', classification: 'INTERNAL', hash: '44aa99...7766', time: '3h ago', verified: true },
  ];

  const snapshots = [
    { id: 'snap-01', name: 'Baseline Attack Surface Q3', type: 'ATTACK_SURFACE', count: 184, hash: '1a2b3c...4d5e', time: 'Sep 10, 2026' },
    { id: 'snap-02', name: 'Post-Scan Delta Snapshot', type: 'ATTACK_SURFACE', count: 196, hash: '7f8a9b...0c1d', time: 'Sep 12, 2026' },
  ];

  const retentionPolicies = [
    { id: 'pol-1', name: 'Raw HTTP Response Retention', type: 'HTTP_RESPONSE', days: 30, action: 'DELETE', status: 'ACTIVE' },
    { id: 'pol-2', name: 'Evidence Records Archival', type: 'EVIDENCE', days: 365, action: 'ARCHIVE', status: 'ACTIVE' },
    { id: 'pol-3', name: 'Telemetry Anonymization', type: 'TELEMETRY', days: 90, action: 'ANONYMIZE', status: 'ACTIVE' },
  ];

  const legalHolds = [
    { id: 'hld-1', name: 'Q3 External Penetration Testing Hold', pattern: 'api.horizon.corp/*', createdBy: 'sec-lead@horizon.corp', status: 'ACTIVE' },
    { id: 'hld-2', name: 'Incident INV-2026-09 Quarantine', pattern: 'vuln.target.corp/*', createdBy: 'incident-resp@horizon.corp', status: 'ACTIVE' },
  ];

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) {
      setSearchResults([]);
      return;
    }
    setLoading(true);
    setTimeout(() => {
      // Client-side search simulation over local records
      const combined = [
        ...observations.map(o => ({ ...o, category: 'Observation', title: `${o.type} Observation on ${o.target}` })),
        ...evidenceItems.map(e => ({ ...e, category: 'Evidence', target: e.target })),
        ...artifacts.map(a => ({ ...a, category: 'Artifact', title: `${a.type} (${a.mime})`, target: a.hash })),
      ];
      const filtered = combined.filter(c => 
        (c.title && c.title.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (c.target && c.target.toLowerCase().includes(searchQuery.toLowerCase())) ||
        (c.type && c.type.toLowerCase().includes(searchQuery.toLowerCase()))
      );
      setSearchResults(filtered);
      setLoading(false);
    }, 200);
  };

  return (
    <div style={{ padding: '24px', color: '#e2e8f0', minHeight: '100vh', background: '#0a0e19' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Database color="#38bdf8" size={26} /> Security Data Plane & Evidence Lake
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '14px', marginTop: '4px' }}>
            Content-addressed immutable evidence lake, universal search, provenance lineage & retention control.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px' }}>
          <Badge variant="info"><Lock size={12} /> Strict Tenant Boundary</Badge>
          <Badge variant="success"><CheckCircle2 size={12} /> SHA-256 Verified</Badge>
        </div>
      </div>

      {/* High-Level Telemetry Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <span style={{ fontSize: '12px', color: '#94a3b8' }}>Total Observations</span>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#38bdf8' }}>
            {metrics.observations_total.toLocaleString()}
          </div>
          <span style={{ fontSize: '11px', color: '#10b981' }}>Across 20 Normalized Types</span>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <span style={{ fontSize: '12px', color: '#94a3b8' }}>Evidence Records</span>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#10b981' }}>
            {metrics.evidence_records_total.toLocaleString()}
          </div>
          <span style={{ fontSize: '11px', color: '#94a3b8' }}>Cryptographically Sealed</span>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <span style={{ fontSize: '12px', color: '#94a3b8' }}>Artifact Storage</span>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#f59e0b' }}>
            {(metrics.storage_bytes_total / (1024 * 1024)).toFixed(1)} MB
          </div>
          <span style={{ fontSize: '11px', color: '#94a3b8' }}>{metrics.artifacts_total} Stored Blobs</span>
        </div>

        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
          <span style={{ fontSize: '12px', color: '#94a3b8' }}>Active Legal Holds</span>
          <div style={{ fontSize: '22px', fontWeight: 'bold', marginTop: '4px', color: '#ef4444' }}>
            {metrics.active_holds_total}
          </div>
          <span style={{ fontSize: '11px', color: '#ef4444' }}>Purge Protection Enforced</span>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div style={{ display: 'flex', borderBottom: '1px solid #1f2937', marginBottom: '20px', gap: '8px' }}>
        {[
          { id: 'search', label: 'Universal Search', icon: Search },
          { id: 'evidence', label: 'Evidence Lake', icon: FileCheck },
          { id: 'artifacts', label: 'Artifacts', icon: Database },
          { id: 'observations', label: 'Observations', icon: Layers },
          { id: 'lineage', label: 'Lineage Graph', icon: GitCommit },
          { id: 'snapshots', label: 'Snapshots & Diffs', icon: Camera },
          { id: 'retention', label: 'Retention & Holds', icon: Shield },
          { id: 'exports', label: 'Exports', icon: Download },
        ].map(tab => {
          const Icon = tab.icon;
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 16px',
                background: 'transparent',
                border: 'none',
                borderBottom: isSelected ? '2px solid #38bdf8' : '2px solid transparent',
                color: isSelected ? '#38bdf8' : '#94a3b8',
                fontWeight: isSelected ? 600 : 400,
                cursor: 'pointer',
                fontSize: '13px',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Universal Search */}
      {activeTab === 'search' && (
        <div>
          <form onSubmit={handleSearch} style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
            <div style={{ position: 'relative', flex: 1 }}>
              <Search size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
              <input
                type="text"
                placeholder="Search by keyword or structured filter (e.g. type:endpoint severity:high target:api.horizon.corp)..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{
                  width: '100%',
                  padding: '10px 12px 10px 40px',
                  background: '#111827',
                  border: '1px solid #374151',
                  borderRadius: '6px',
                  color: '#fff',
                  fontSize: '14px',
                }}
              />
            </div>
            <button
              type="submit"
              style={{
                padding: '0 20px',
                background: '#0284c7',
                border: 'none',
                borderRadius: '6px',
                color: '#fff',
                fontWeight: 600,
                cursor: 'pointer',
              }}
            >
              Search
            </button>
          </form>

          {/* Structured Query Syntax Helper */}
          <div style={{ display: 'flex', gap: '8px', marginBottom: '16px', fontSize: '12px', color: '#94a3b8' }}>
            <span>Quick Filters:</span>
            {['type:http', 'severity:high', 'confidence:confirmed', 'freshness:current'].map(chip => (
              <span
                key={chip}
                onClick={() => { setSearchQuery(chip); }}
                style={{ background: '#1f2937', padding: '2px 8px', borderRadius: '4px', cursor: 'pointer', color: '#38bdf8' }}
              >
                {chip}
              </span>
            ))}
          </div>

          {/* Results Table */}
          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#1f2937', color: '#94a3b8' }}>
                  <th style={{ padding: '12px' }}>Category</th>
                  <th style={{ padding: '12px' }}>Entity / Target</th>
                  <th style={{ padding: '12px' }}>Classification / Severity</th>
                  <th style={{ padding: '12px' }}>Hash / Reference</th>
                  <th style={{ padding: '12px' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {(searchResults.length > 0 ? searchResults : observations).map((item, idx) => (
                  <tr key={idx} style={{ borderBottom: '1px solid #1f2937' }}>
                    <td style={{ padding: '12px' }}>
                      <Badge variant="info">{item.category || item.type}</Badge>
                    </td>
                    <td style={{ padding: '12px', fontWeight: 600 }}>{item.title || item.target}</td>
                    <td style={{ padding: '12px' }}>
                      <Badge variant={item.classification === 'RESTRICTED' ? 'error' : 'warning'}>
                        {item.classification || item.confidence || 'INTERNAL'}
                      </Badge>
                    </td>
                    <td style={{ padding: '12px', fontFamily: 'monospace', color: '#94a3b8' }}>{item.hash}</td>
                    <td style={{ padding: '12px' }}>
                      <button
                        onClick={() => setSelectedItem(item)}
                        style={{ background: 'transparent', border: '1px solid #374151', color: '#38bdf8', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px' }}
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 2: Evidence Lake */}
      {activeTab === 'evidence' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1f2937', color: '#94a3b8' }}>
                <th style={{ padding: '12px' }}>ID</th>
                <th style={{ padding: '12px' }}>Title</th>
                <th style={{ padding: '12px' }}>Target Endpoint</th>
                <th style={{ padding: '12px' }}>Confidence</th>
                <th style={{ padding: '12px' }}>Classification</th>
                <th style={{ padding: '12px' }}>Artifact Binding</th>
              </tr>
            </thead>
            <tbody>
              {evidenceItems.map(item => (
                <tr key={item.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '12px', fontWeight: 600 }}>{item.id}</td>
                  <td style={{ padding: '12px' }}>{item.title}</td>
                  <td style={{ padding: '12px', color: '#38bdf8' }}>{item.target}</td>
                  <td style={{ padding: '12px' }}><Badge variant="success">{item.confidence}</Badge></td>
                  <td style={{ padding: '12px' }}><Badge variant="error">{item.classification}</Badge></td>
                  <td style={{ padding: '12px', fontFamily: 'monospace' }}>{item.artifact}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Artifacts */}
      {activeTab === 'artifacts' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1f2937', color: '#94a3b8' }}>
                <th style={{ padding: '12px' }}>Artifact ID</th>
                <th style={{ padding: '12px' }}>Type & MIME</th>
                <th style={{ padding: '12px' }}>Size</th>
                <th style={{ padding: '12px' }}>SHA-256 Digest</th>
                <th style={{ padding: '12px' }}>Integrity</th>
                <th style={{ padding: '12px' }}>Download Token</th>
              </tr>
            </thead>
            <tbody>
              {artifacts.map(item => (
                <tr key={item.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '12px', fontWeight: 600 }}>{item.id}</td>
                  <td style={{ padding: '12px' }}>{item.type} <span style={{ color: '#94a3b8' }}>({item.mime})</span></td>
                  <td style={{ padding: '12px' }}>{item.size}</td>
                  <td style={{ padding: '12px', fontFamily: 'monospace', color: '#94a3b8' }}>{item.hash}</td>
                  <td style={{ padding: '12px' }}><Badge variant="success">PASS</Badge></td>
                  <td style={{ padding: '12px' }}>
                    <button style={{ background: '#1e293b', border: '1px solid #334155', color: '#38bdf8', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <Download size={12} /> Get Signed URL
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 4: Observations */}
      {activeTab === 'observations' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1f2937', color: '#94a3b8' }}>
                <th style={{ padding: '12px' }}>Obs ID</th>
                <th style={{ padding: '12px' }}>Type</th>
                <th style={{ padding: '12px' }}>Target Reference</th>
                <th style={{ padding: '12px' }}>Freshness</th>
                <th style={{ padding: '12px' }}>Source Collector</th>
                <th style={{ padding: '12px' }}>Observed</th>
              </tr>
            </thead>
            <tbody>
              {observations.map(item => (
                <tr key={item.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '12px', fontWeight: 600 }}>{item.id}</td>
                  <td style={{ padding: '12px' }}><Badge variant="info">{item.type}</Badge></td>
                  <td style={{ padding: '12px', color: '#38bdf8' }}>{item.target}</td>
                  <td style={{ padding: '12px' }}><Badge variant={item.freshness === 'CURRENT' ? 'success' : 'warning'}>{item.freshness}</Badge></td>
                  <td style={{ padding: '12px' }}>{item.source}</td>
                  <td style={{ padding: '12px', color: '#94a3b8' }}>{item.time}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 5: Lineage Graph */}
      {activeTab === 'lineage' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '24px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '12px' }}>Security Data Lineage Flow</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '24px' }}>
            Authoritative 7-stage evidence trace from workload dispatch down to final report publication.
          </p>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: '#0a0e19', padding: '24px', borderRadius: '8px', border: '1px solid #1e293b' }}>
            <div style={{ textAlign: 'center' }}>
              <div style={{ width: '44px', height: '44px', borderRadius: '50%', background: '#0284c7', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 8px' }}>
                <Layers size={20} color="#fff" />
              </div>
              <span style={{ fontSize: '12px', fontWeight: 600 }}>Execution</span>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Fenced Worker</div>
            </div>
            <div style={{ color: '#38bdf8', fontWeight: 'bold' }}>&rarr;</div>

            <div style={{ textAlign: 'center' }}>
              <div style={{ width: '44px', height: '44px', borderRadius: '50%', background: '#3b82f6', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 8px' }}>
                <Search size={20} color="#fff" />
              </div>
              <span style={{ fontSize: '12px', fontWeight: 600 }}>Observation</span>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Normalized</div>
            </div>
            <div style={{ color: '#38bdf8', fontWeight: 'bold' }}>&rarr;</div>

            <div style={{ textAlign: 'center' }}>
              <div style={{ width: '44px', height: '44px', borderRadius: '50%', background: '#8b5cf6', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 8px' }}>
                <Database size={20} color="#fff" />
              </div>
              <span style={{ fontSize: '12px', fontWeight: 600 }}>Artifact</span>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Content-Addressed</div>
            </div>
            <div style={{ color: '#38bdf8', fontWeight: 'bold' }}>&rarr;</div>

            <div style={{ textAlign: 'center' }}>
              <div style={{ width: '44px', height: '44px', borderRadius: '50%', background: '#10b981', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 8px' }}>
                <FileCheck size={20} color="#fff" />
              </div>
              <span style={{ fontSize: '12px', fontWeight: 600 }}>Evidence</span>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Immutable Sealed</div>
            </div>
            <div style={{ color: '#38bdf8', fontWeight: 'bold' }}>&rarr;</div>

            <div style={{ textAlign: 'center' }}>
              <div style={{ width: '44px', height: '44px', borderRadius: '50%', background: '#ef4444', display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 8px' }}>
                <Shield size={20} color="#fff" />
              </div>
              <span style={{ fontSize: '12px', fontWeight: 600 }}>Finding</span>
              <div style={{ fontSize: '11px', color: '#94a3b8' }}>Deduplicated</div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 6: Snapshots */}
      {activeTab === 'snapshots' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', overflow: 'hidden' }}>
          <div style={{ padding: '16px', display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #1f2937' }}>
            <span style={{ fontWeight: 600 }}>Point-in-Time Snapshots</span>
            <button style={{ background: '#0284c7', color: '#fff', border: 'none', padding: '6px 14px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px' }}>
              + Take Snapshot
            </button>
          </div>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
            <thead>
              <tr style={{ background: '#1f2937', color: '#94a3b8' }}>
                <th style={{ padding: '12px' }}>Name</th>
                <th style={{ padding: '12px' }}>Type</th>
                <th style={{ padding: '12px' }}>Entities</th>
                <th style={{ padding: '12px' }}>Fingerprint Hash</th>
                <th style={{ padding: '12px' }}>Date</th>
                <th style={{ padding: '12px' }}>Diff Action</th>
              </tr>
            </thead>
            <tbody>
              {snapshots.map(item => (
                <tr key={item.id} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '12px', fontWeight: 600 }}>{item.name}</td>
                  <td style={{ padding: '12px' }}><Badge variant="info">{item.type}</Badge></td>
                  <td style={{ padding: '12px' }}>{item.count} items</td>
                  <td style={{ padding: '12px', fontFamily: 'monospace', color: '#94a3b8' }}>{item.hash}</td>
                  <td style={{ padding: '12px', color: '#94a3b8' }}>{item.time}</td>
                  <td style={{ padding: '12px' }}>
                    <button style={{ background: '#1e293b', border: '1px solid #334155', color: '#38bdf8', padding: '4px 10px', borderRadius: '4px', cursor: 'pointer', fontSize: '12px' }}>
                      Compare Diff
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 7: Retention & Legal Holds */}
      {activeTab === 'retention' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 'bold', marginBottom: '12px' }}>Data Retention Policies</h3>
            {retentionPolicies.map(pol => (
              <div key={pol.id} style={{ padding: '10px', background: '#0a0e19', borderRadius: '6px', border: '1px solid #1e293b', marginBottom: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '13px' }}>{pol.name}</div>
                  <span style={{ fontSize: '11px', color: '#94a3b8' }}>{pol.type} &bull; {pol.days} Days &bull; Action: {pol.action}</span>
                </div>
                <Badge variant="success">{pol.status}</Badge>
              </div>
            ))}
          </div>

          <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '16px' }}>
            <h3 style={{ fontSize: '15px', fontWeight: 'bold', marginBottom: '12px', color: '#ef4444' }}>Active Legal / Investigation Holds</h3>
            {legalHolds.map(hold => (
              <div key={hold.id} style={{ padding: '10px', background: '#0a0e19', borderRadius: '6px', border: '1px solid #7f1d1d', marginBottom: '8px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div style={{ fontWeight: 600, fontSize: '13px', color: '#f87171' }}>{hold.name}</div>
                  <span style={{ fontSize: '11px', color: '#94a3b8' }}>Pattern: {hold.pattern} &bull; By: {hold.createdBy}</span>
                </div>
                <Badge variant="error">{hold.status}</Badge>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 8: Exports */}
      {activeTab === 'exports' && (
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: '8px', padding: '24px' }}>
          <h3 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '12px' }}>Reproducible Security Data Exports</h3>
          <p style={{ color: '#94a3b8', fontSize: '13px', marginBottom: '20px' }}>
            Generate sanitized, field-redacted compliance exports streaming through Phase 28 execution workloads.
          </p>
          <div style={{ display: 'flex', gap: '12px' }}>
            {['JSON', 'CSV', 'NDJSON', 'MARKDOWN', 'HTML', 'SARIF'].map(fmt => (
              <button
                key={fmt}
                style={{
                  padding: '10px 20px',
                  background: '#1e293b',
                  border: '1px solid #334155',
                  color: '#38bdf8',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '13px',
                }}
              >
                Export {fmt}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
