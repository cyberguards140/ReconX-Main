import React, { useState, useEffect } from 'react';
import {
  Tag,
  Search,
  Filter,
  Layers,
  Database,
  ShieldCheck,
  AlertTriangle,
  HelpCircle,
  Edit3,
  Download,
  CheckCircle,
  Clock,
  Eye,
  RefreshCw,
  ChevronRight,
  Code2,
  FileText
} from 'lucide-react';

const API_BASE = '/api/v1/classifications';

export default function InputClassificationCockpitView({ activeProject, onNavigate }) {
  const targetId = activeProject?.id || activeProject?.target || 'default';

  const [activeTab, setActiveTab] = useState('explorer');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Data states
  const [classifications, setClassifications] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [unknownQueue, setUnknownQueue] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [selectedParameter, setSelectedParameter] = useState(null);
  const [parameterDetails, setParameterDetails] = useState(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [familyFilter, setFamilyFilter] = useState('');
  const [confidenceFilter, setConfidenceFilter] = useState('');

  // Override Modal
  const [overrideModalOpen, setOverrideModalOpen] = useState(false);
  const [overrideParamId, setOverrideParamId] = useState('');
  const [overrideType, setOverrideType] = useState('identifier');
  const [overrideReason, setOverrideReason] = useState('');
  const [overrideSubmitting, setOverrideSubmitting] = useState(false);

  // Fetch Summary & Data
  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      // 1. Fetch Classifications
      const params = new URLSearchParams({ limit: '100', offset: '0' });
      if (typeFilter) params.append('cls_type', typeFilter);
      if (familyFilter) params.append('family', familyFilter);
      if (confidenceFilter) params.append('confidence', confidenceFilter);

      const resList = await fetch(`${API_BASE}/${targetId}/list?${params.toString()}`);
      if (resList.ok) {
        const data = await resList.json();
        setClassifications(data.classifications || []);
        setTotalCount(data.total || 0);
      }

      // 2. Fetch Unknown Queue
      const resUnknown = await fetch(`${API_BASE}/${targetId}/unknown`);
      if (resUnknown.ok) {
        const dataUnknown = await resUnknown.json();
        setUnknownQueue(dataUnknown.unknown_parameters || []);
      }

      // 3. Fetch Conflicts
      const resConflicts = await fetch(`${API_BASE}/${targetId}/conflicts`);
      if (resConflicts.ok) {
        const dataConflicts = await resConflicts.json();
        setConflicts(dataConflicts.conflicts || []);
      }
    } catch (err) {
      setError(err.message || 'Failed to connect to classification API');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [targetId, typeFilter, familyFilter, confidenceFilter]);

  // Load Parameter Details
  const handleSelectParameter = async (paramId) => {
    setSelectedParameter(paramId);
    try {
      const res = await fetch(`${API_BASE}/${targetId}/parameter/${paramId}`);
      if (res.ok) {
        const data = await res.json();
        setParameterDetails(data);
      }
    } catch (e) {
      console.error('Failed to load parameter details', e);
    }
  };

  // Submit Manual Override
  const handleSubmitOverride = async (e) => {
    e.preventDefault();
    if (!overrideParamId) return;
    setOverrideSubmitting(true);
    try {
      const res = await fetch(`${API_BASE}/${targetId}/override`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          parameter_id: overrideParamId,
          classification_type: overrideType,
          applied_by: 'Analyst',
          reason: overrideReason || 'Manual validation in Horizon Cockpit',
        }),
      });
      if (res.ok) {
        setOverrideModalOpen(false);
        setOverrideParamId('');
        setOverrideReason('');
        await fetchData();
        if (selectedParameter === overrideParamId) {
          handleSelectParameter(overrideParamId);
        }
      }
    } catch (err) {
      alert('Failed to apply override: ' + err.message);
    } finally {
      setOverrideSubmitting(false);
    }
  };

  // Export
  const handleExport = (format) => {
    window.open(`${API_BASE}/${targetId}/export?format=${format}`, '_blank');
  };

  // Filtered List by Search Term
  const filteredClassifications = classifications.filter((c) => {
    if (!searchTerm) return true;
    const s = searchTerm.toLowerCase();
    return (
      c.parameter_id.toLowerCase().includes(s) ||
      c.classification_type.toLowerCase().includes(s) ||
      c.classification_family.toLowerCase().includes(s)
    );
  });

  return (
    <div style={{ padding: '24px', backgroundColor: '#0f172a', color: '#e2e8f0', minHeight: '100vh', fontFamily: 'Inter, system-ui, sans-serif' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ padding: '8px', borderRadius: '8px', backgroundColor: '#1e293b', border: '1px solid #334155' }}>
              <Tag size={24} style={{ color: '#38bdf8' }} />
            </div>
            <div>
              <h1 style={{ fontSize: '22px', fontWeight: '700', color: '#f8fafc', margin: 0 }}>Input Classification Engine</h1>
              <span style={{ fontSize: '13px', color: '#94a3b8' }}>
                Generation 5 Layer 3 • Multi-Label Semantic & Value Inference • Target: <span style={{ color: '#38bdf8' }}>{targetId}</span>
              </span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: '12px' }}>
          <button
            onClick={() => setOverrideModalOpen(true)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#0284c7',
              color: '#ffffff',
              border: 'none',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontWeight: '500',
              fontSize: '13px',
            }}
          >
            <Edit3 size={15} /> Manual Override
          </button>
          <button
            onClick={() => handleExport('json')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#1e293b',
              color: '#94a3b8',
              border: '1px solid #334155',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontWeight: '500',
              fontSize: '13px',
            }}
          >
            <Download size={15} /> Export JSON
          </button>
          <button
            onClick={fetchData}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              backgroundColor: '#1e293b',
              color: '#94a3b8',
              border: '1px solid #334155',
              padding: '8px 14px',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '13px',
            }}
          >
            <RefreshCw size={15} /> Refresh
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '24px' }}>
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: '500', marginBottom: '6px' }}>TOTAL CLASSIFICATIONS</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#f8fafc' }}>{totalCount}</div>
          <div style={{ fontSize: '12px', color: '#38bdf8', marginTop: '4px' }}>Multi-label active models</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: '500', marginBottom: '6px' }}>CONFIRMED & HIGH CONFIDENCE</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#22c55e' }}>
            {classifications.filter((c) => c.confidence_level === 'confirmed' || c.confidence_level === 'high').length}
          </div>
          <div style={{ fontSize: '12px', color: '#86efac', marginTop: '4px' }}>Schema or multi-source validated</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: '500', marginBottom: '6px' }}>UNKNOWN REVIEW QUEUE</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: '#eab308' }}>{unknownQueue.length}</div>
          <div style={{ fontSize: '12px', color: '#fef08a', marginTop: '4px' }}>Preserving uncertainty</div>
        </div>

        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' }}>
          <div style={{ fontSize: '12px', color: '#94a3b8', fontWeight: '500', marginBottom: '6px' }}>CONTRADICTIONS DETECTED</div>
          <div style={{ fontSize: '24px', fontWeight: '700', color: conflicts.length > 0 ? '#ef4444' : '#94a3b8' }}>{conflicts.length}</div>
          <div style={{ fontSize: '12px', color: '#f87171', marginTop: '4px' }}>Cross-source semantic conflicts</div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', borderBottom: '1px solid #334155', marginBottom: '20px' }}>
        {[
          { id: 'explorer', label: 'Classification Explorer', icon: Layers },
          { id: 'unknown', label: `Unknown Queue (${unknownQueue.length})`, icon: HelpCircle },
          { id: 'conflicts', label: `Contradictions (${conflicts.length})`, icon: AlertTriangle },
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
                padding: '12px 18px',
                backgroundColor: 'transparent',
                border: 'none',
                borderBottom: isActive ? '2px solid #38bdf8' : '2px solid transparent',
                color: isActive ? '#38bdf8' : '#94a3b8',
                fontWeight: isActive ? '600' : '500',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab 1: Classification Explorer */}
      {activeTab === 'explorer' && (
        <div>
          {/* Filter Bar */}
          <div style={{ display: 'flex', gap: '12px', marginBottom: '16px', flexWrap: 'wrap' }}>
            <div style={{ flex: '1', minWidth: '240px', position: 'relative' }}>
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '10px', color: '#64748b' }} />
              <input
                type="text"
                placeholder="Search parameter ID, classification, or family..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 12px 8px 36px',
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '6px',
                  color: '#e2e8f0',
                  fontSize: '13px',
                }}
              />
            </div>

            <select
              value={confidenceFilter}
              onChange={(e) => setConfidenceFilter(e.target.value)}
              style={{ padding: '8px 12px', backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '6px', color: '#e2e8f0', fontSize: '13px' }}
            >
              <option value="">All Confidence Levels</option>
              <option value="confirmed">CONFIRMED (1.00)</option>
              <option value="high">HIGH (0.75+)</option>
              <option value="medium">MEDIUM (0.40+)</option>
              <option value="low">LOW (&lt;0.40)</option>
              <option value="unknown">UNKNOWN (0.00)</option>
            </select>

            <select
              value={familyFilter}
              onChange={(e) => setFamilyFilter(e.target.value)}
              style={{ padding: '8px 12px', backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '6px', color: '#e2e8f0', fontSize: '13px' }}
            >
              <option value="">All Families</option>
              <option value="identity">Identity</option>
              <option value="value_type">Value Type</option>
              <option value="navigation">Navigation</option>
              <option value="query_control">Query Control</option>
              <option value="network_reference">Network Reference</option>
              <option value="authentication">Authentication</option>
              <option value="session">Session</option>
              <option value="structured_data">Structured Data</option>
              <option value="authorization_context">Authorization Context</option>
            </select>
          </div>

          {/* Table & Details Layout */}
          <div style={{ display: 'grid', gridTemplateColumns: selectedParameter ? '1.5fr 1fr' : '1fr', gap: '20px' }}>
            {/* Table */}
            <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', overflow: 'hidden' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
                <thead>
                  <tr style={{ backgroundColor: '#0f172a', borderBottom: '1px solid #334155', textAlign: 'left', color: '#94a3b8' }}>
                    <th style={{ padding: '12px 16px' }}>Parameter ID</th>
                    <th style={{ padding: '12px 16px' }}>Classification</th>
                    <th style={{ padding: '12px 16px' }}>Family</th>
                    <th style={{ padding: '12px 16px', textAlign: 'center' }}>Confidence</th>
                    <th style={{ padding: '12px 16px', textAlign: 'center' }}>Sources</th>
                    <th style={{ padding: '12px 16px', textAlign: 'right' }}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredClassifications.length === 0 ? (
                    <tr>
                      <td colSpan="6" style={{ padding: '24px', textAlign: 'center', color: '#64748b' }}>
                        No classifications found matching criteria.
                      </td>
                    </tr>
                  ) : (
                    filteredClassifications.map((item) => {
                      const conf = item.confidence_level;
                      const confBg =
                        conf === 'confirmed' || conf === 'high'
                          ? 'rgba(34, 197, 94, 0.15)'
                          : conf === 'medium'
                          ? 'rgba(234, 179, 8, 0.15)'
                          : 'rgba(148, 163, 184, 0.15)';
                      const confColor =
                        conf === 'confirmed' || conf === 'high'
                          ? '#4ade80'
                          : conf === 'medium'
                          ? '#facc15'
                          : '#94a3b8';

                      return (
                        <tr
                          key={item.classification_id}
                          style={{
                            borderBottom: '1px solid #334155',
                            backgroundColor: selectedParameter === item.parameter_id ? 'rgba(56, 189, 248, 0.08)' : 'transparent',
                          }}
                        >
                          <td style={{ padding: '12px 16px', fontWeight: '600', color: '#f8fafc' }}>
                            {item.parameter_id}
                          </td>
                          <td style={{ padding: '12px 16px' }}>
                            <span style={{ padding: '3px 8px', borderRadius: '4px', backgroundColor: '#334155', color: '#38bdf8', fontWeight: '500' }}>
                              {item.classification_type.toUpperCase()}
                            </span>
                            {item.is_user_defined && (
                              <span style={{ marginLeft: '6px', fontSize: '11px', color: '#a855f7', fontWeight: '600' }}>[USER]</span>
                            )}
                          </td>
                          <td style={{ padding: '12px 16px', color: '#cbd5e1' }}>{item.classification_family}</td>
                          <td style={{ padding: '12px 16px', textAlign: 'center' }}>
                            <span style={{ padding: '3px 8px', borderRadius: '4px', backgroundColor: confBg, color: confColor, fontWeight: '600', fontSize: '11px' }}>
                              {conf.toUpperCase()} ({item.confidence_score.toFixed(2)})
                            </span>
                          </td>
                          <td style={{ padding: '12px 16px', textAlign: 'center', color: '#94a3b8', fontSize: '12px' }}>
                            {item.source_types?.join(', ') || 'name'}
                          </td>
                          <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                            <button
                              onClick={() => handleSelectParameter(item.parameter_id)}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: '4px',
                                padding: '4px 10px',
                                backgroundColor: '#0284c7',
                                color: '#ffffff',
                                border: 'none',
                                borderRadius: '4px',
                                cursor: 'pointer',
                                fontSize: '12px',
                              }}
                            >
                              <Eye size={12} /> Inspect
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Parameter Inspector Panel */}
            {selectedParameter && parameterDetails && (
              <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '18px', height: 'fit-content' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px', borderBottom: '1px solid #334155', paddingBottom: '10px' }}>
                  <div>
                    <div style={{ fontSize: '11px', color: '#94a3b8' }}>INSPECTING PARAMETER</div>
                    <div style={{ fontSize: '16px', fontWeight: '700', color: '#38bdf8' }}>{selectedParameter}</div>
                  </div>
                  <button
                    onClick={() => setSelectedParameter(null)}
                    style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: '16px' }}
                  >
                    ×
                  </button>
                </div>

                <div style={{ marginBottom: '16px' }}>
                  <div style={{ fontSize: '12px', fontWeight: '600', color: '#f8fafc', marginBottom: '8px' }}>MULTI-LABEL CLASSIFICATIONS</div>
                  {parameterDetails.classifications?.map((c) => (
                    <div key={c.classification_id} style={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', padding: '12px', marginBottom: '10px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                        <span style={{ fontWeight: '700', color: '#38bdf8' }}>{c.classification_type.toUpperCase()}</span>
                        <span style={{ fontSize: '11px', color: '#4ade80', fontWeight: '600' }}>
                          {c.confidence_level.toUpperCase()} ({c.confidence_score.toFixed(2)})
                        </span>
                      </div>
                      <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '8px' }}>Family: {c.classification_family}</div>

                      <div style={{ fontSize: '11px', fontWeight: '600', color: '#cbd5e1', marginBottom: '4px' }}>CONFIDENCE FACTORS:</div>
                      {c.confidence_factors?.map((f, i) => (
                        <div key={i} style={{ fontSize: '11px', color: '#94a3b8', paddingLeft: '8px', borderLeft: '2px solid #0284c7', marginBottom: '3px' }}>
                          {f}
                        </div>
                      ))}

                      {/* Evidence */}
                      {parameterDetails.evidence_by_classification?.[c.classification_id]?.length > 0 && (
                        <div style={{ marginTop: '8px' }}>
                          <div style={{ fontSize: '11px', fontWeight: '600', color: '#cbd5e1', marginBottom: '4px' }}>SUPPORTING EVIDENCE:</div>
                          {parameterDetails.evidence_by_classification[c.classification_id].map((ev) => (
                            <div key={ev.evidence_id} style={{ fontSize: '11px', color: '#64748b', marginBottom: '2px' }}>
                              • [{ev.source_type.toUpperCase()}] {ev.description} (weight: {ev.weight})
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Audit History */}
                {parameterDetails.history?.length > 0 && (
                  <div>
                    <div style={{ fontSize: '12px', fontWeight: '600', color: '#f8fafc', marginBottom: '8px' }}>CLASSIFICATION HISTORY</div>
                    <div style={{ maxHeight: '160px', overflowY: 'auto' }}>
                      {parameterDetails.history.map((h) => (
                        <div key={h.record_id} style={{ fontSize: '11px', color: '#94a3b8', padding: '6px', borderBottom: '1px solid #334155' }}>
                          <span style={{ color: '#38bdf8' }}>{h.classification_type}</span>: {h.old_confidence || 'initial'} → {h.new_confidence} ({h.trigger_reason})
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab 2: Unknown Queue */}
      {activeTab === 'unknown' && (
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', marginBottom: '8px' }}>UNKNOWN Input Review Queue</h2>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
            In accordance with Rule 4 (Preserve Uncertainty), these parameters exhibit ambiguous or insufficient observable evidence.
            Analysts can examine them or assign explicit overrides.
          </p>

          {unknownQueue.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#4ade80' }}>
              <CheckCircle size={32} style={{ margin: '0 auto 12px auto' }} />
              <div>All discovered parameters have sufficient evidence to form candidate classifications.</div>
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '12px' }}>
              {unknownQueue.map((pid) => (
                <div key={pid} style={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', padding: '14px' }}>
                  <div style={{ fontWeight: '600', color: '#f8fafc', marginBottom: '4px' }}>{pid}</div>
                  <div style={{ fontSize: '12px', color: '#eab308', marginBottom: '10px' }}>Status: Insufficient signals</div>
                  <button
                    onClick={() => {
                      setOverrideParamId(pid);
                      setOverrideModalOpen(true);
                    }}
                    style={{
                      width: '100%',
                      padding: '6px',
                      backgroundColor: '#0284c7',
                      color: '#ffffff',
                      border: 'none',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      fontSize: '12px',
                      fontWeight: '500',
                    }}
                  >
                    Assign Manual Classification
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Contradictions */}
      {activeTab === 'conflicts' && (
        <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '16px', fontWeight: '700', color: '#f8fafc', marginBottom: '8px' }}>Classification Contradictions & Conflicts</h2>
          <p style={{ fontSize: '13px', color: '#94a3b8', marginBottom: '16px' }}>
            Stage 52 preserves competing observations across multiple sources rather than overwriting or forcing premature resolution.
          </p>

          {conflicts.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#4ade80' }}>
              <CheckCircle size={32} style={{ margin: '0 auto 12px auto' }} />
              <div>Zero contradictions detected. All observation sources are in agreement.</div>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {conflicts.map((con) => (
                <div key={con.contradiction_id} style={{ backgroundColor: '#0f172a', border: '1px solid #ef4444', borderRadius: '6px', padding: '16px' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                    <span style={{ fontWeight: '700', color: '#f8fafc' }}>Parameter: {con.parameter_id}</span>
                    <span style={{ padding: '2px 8px', borderRadius: '4px', backgroundColor: con.resolved ? 'rgba(34, 197, 94, 0.2)' : 'rgba(239, 68, 68, 0.2)', color: con.resolved ? '#4ade80' : '#f87171', fontSize: '11px', fontWeight: '600' }}>
                      {con.resolved ? 'RESOLVED' : 'UNRESOLVED'}
                    </span>
                  </div>
                  <div style={{ fontSize: '13px', color: '#e2e8f0', marginBottom: '8px' }}>{con.explanation}</div>
                  <div style={{ display: 'flex', gap: '16px', fontSize: '12px', color: '#94a3b8' }}>
                    <div>Observation A: <span style={{ color: '#38bdf8' }}>{con.primary_type}</span></div>
                    <div>Observation B: <span style={{ color: '#f43f5e' }}>{con.conflicting_type}</span></div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Manual Override Modal */}
      {overrideModalOpen && (
        <div style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(0, 0, 0, 0.7)', display: 'flex', justifyContent: 'center', alignItems: 'center', zIndex: 1000 }}>
          <div style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '24px', width: '480px', maxWidth: '90%' }}>
            <h3 style={{ fontSize: '18px', fontWeight: '700', color: '#f8fafc', marginTop: 0, marginBottom: '16px' }}>Apply Manual Classification Override</h3>
            <form onSubmit={handleSubmitOverride}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Parameter ID</label>
                <input
                  type="text"
                  required
                  value={overrideParamId}
                  onChange={(e) => setOverrideParamId(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#e2e8f0', fontSize: '13px' }}
                />
              </div>

              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Classification Type</label>
                <select
                  value={overrideType}
                  onChange={(e) => setOverrideType(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#e2e8f0', fontSize: '13px' }}
                >
                  <option value="identifier">IDENTIFIER</option>
                  <option value="resource_reference">RESOURCE_REFERENCE</option>
                  <option value="search_query">SEARCH_QUERY</option>
                  <option value="pagination">PAGINATION</option>
                  <option value="filter">FILTER</option>
                  <option value="sort_control">SORT_CONTROL</option>
                  <option value="url">URL</option>
                  <option value="redirect_target">REDIRECT_TARGET</option>
                  <option value="token_like">TOKEN_LIKE</option>
                  <option value="secret_like">SECRET_LIKE</option>
                  <option value="authentication_related">AUTHENTICATION_RELATED</option>
                  <option value="session_related">SESSION_RELATED</option>
                  <option value="role_related">ROLE_RELATED</option>
                </select>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>Analyst Rationale</label>
                <textarea
                  rows="3"
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="Explain why this input is assigned this classification..."
                  style={{ width: '100%', padding: '8px 12px', backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '6px', color: '#e2e8f0', fontSize: '13px' }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={() => setOverrideModalOpen(false)}
                  style={{ padding: '8px 14px', backgroundColor: 'transparent', border: '1px solid #475569', color: '#94a3b8', borderRadius: '6px', cursor: 'pointer', fontSize: '13px' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={overrideSubmitting}
                  style={{ padding: '8px 16px', backgroundColor: '#0284c7', border: 'none', color: '#ffffff', borderRadius: '6px', cursor: 'pointer', fontSize: '13px', fontWeight: '500' }}
                >
                  {overrideSubmitting ? 'Applying...' : 'Confirm Override'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
