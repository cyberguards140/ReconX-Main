import React, { useState, useEffect } from 'react';
import { 
  Network, 
  Search, 
  Lightbulb, 
  Compass, 
  GitMerge, 
  CheckCircle2, 
  AlertTriangle, 
  RefreshCw, 
  ShieldAlert,
  Layers,
  ArrowRight
} from 'lucide-react';
import { apiFetch } from '../api/client';

export default function IntelligenceView({ activeProject }) {
  const [graphSummary, setGraphSummary] = useState(null);
  const [insights, setInsights] = useState([]);
  const [hypotheses, setHypotheses] = useState([]);
  const [correlations, setCorrelations] = useState([]);
  const [queryText, setQueryText] = useState('');
  const [queryResult, setQueryResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [querying, setQuerying] = useState(false);

  const fetchIntelligence = async () => {
    if (!activeProject?.id) return;
    setLoading(true);
    try {
      const [graphRes, insightsRes, hypRes, corrRes] = await Promise.all([
        apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/graph`),
        apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/insights`),
        apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/hypotheses`),
        apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/correlations`),
      ]);

      if (graphRes.ok) setGraphSummary(await graphRes.json());
      if (insightsRes.ok) setInsights(await insightsRes.json());
      if (hypRes.ok) setHypotheses(await hypRes.json());
      if (corrRes.ok) setCorrelations(await corrRes.json());
    } catch (err) {
      console.error('Failed to load intelligence data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIntelligence();
  }, [activeProject?.id]);

  const handleExecuteQuery = async (e) => {
    e.preventDefault();
    if (!queryText.trim() || !activeProject?.id) return;
    setQuerying(true);
    try {
      const res = await apiFetch(`/api/v1/projects/${activeProject.id}/intelligence/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ natural_query: queryText }),
      });
      if (res.ok) {
        setQueryResult(await res.json());
      }
    } catch (err) {
      console.error('Failed to execute query:', err);
    } finally {
      setQuerying(false);
    }
  };

  if (!activeProject) {
    return (
      <div style={{ padding: '32px', textAlign: 'center', color: '#94a3b8' }}>
        Please select a project to view security intelligence.
      </div>
    );
  }

  return (
    <div style={{ padding: '24px', maxWidth: '1400px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#f8fafc', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Network className="text-cyan-400" /> Security Intelligence & Knowledge Graph
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '0.875rem' }}>
            Reasoning across assets, endpoints, hypotheses, correlations, and natural queries for {activeProject.name}.
          </p>
        </div>
        <button
          onClick={fetchIntelligence}
          disabled={loading}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '8px 14px',
            background: '#1e293b',
            color: '#f8fafc',
            borderRadius: '6px',
            border: '1px solid #334155',
            cursor: 'pointer'
          }}
        >
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {/* Natural Language Query Layer */}
      <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px', marginBottom: '24px' }}>
        <h2 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#f8fafc', marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Search size={18} className="text-emerald-400" /> Natural Language Security Query
        </h2>
        <form onSubmit={handleExecuteQuery} style={{ display: 'flex', gap: '12px' }}>
          <input
            type="text"
            value={queryText}
            onChange={(e) => setQueryText(e.target.value)}
            placeholder="e.g. 'Show all unauthenticated endpoints with high findings', 'Find parameters named token'"
            style={{
              flex: 1,
              padding: '10px 14px',
              background: '#0b0f19',
              border: '1px solid #334155',
              borderRadius: '6px',
              color: '#f8fafc',
              fontSize: '0.875rem',
            }}
          />
          <button
            type="submit"
            disabled={querying || !queryText.trim()}
            style={{
              padding: '10px 18px',
              background: '#2563eb',
              color: '#fff',
              fontWeight: '600',
              borderRadius: '6px',
              border: 'none',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '6px'
            }}
          >
            {querying ? 'Compiling...' : 'Run Query'}
          </button>
        </form>

        {/* Query Result Viewer */}
        {queryResult && (
          <div style={{ marginTop: '16px', background: '#0b0f19', border: '1px solid #223049', borderRadius: '6px', padding: '16px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '8px' }}>
              <span style={{ color: '#10b981', fontWeight: '600', fontSize: '0.875rem' }}>
                Found {queryResult.result_count} matching entities
              </span>
              <span style={{ color: '#94a3b8', fontSize: '0.75rem' }}>{queryResult.explanation}</span>
            </div>
            {queryResult.results?.length > 0 ? (
              <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem', color: '#cbd5e1' }}>
                  <thead>
                    <tr style={{ borderBottom: '1px solid #1e293b', textAlign: 'left' }}>
                      <th style={{ padding: '6px' }}>ID</th>
                      <th style={{ padding: '6px' }}>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {queryResult.results.map((r, idx) => (
                      <tr key={idx} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                        <td style={{ padding: '6px', color: '#38bdf8' }}>{r.id || `item_${idx}`}</td>
                        <td style={{ padding: '6px' }}>{JSON.stringify(r)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div style={{ color: '#94a3b8', fontSize: '0.8rem' }}>No matching records found.</div>
            )}
          </div>
        )}
      </div>

      {/* Grid: Graph Summary, Insights, Hypotheses */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '24px' }}>
        {/* Knowledge Graph Card */}
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#f8fafc', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Layers size={18} className="text-cyan-400" /> Knowledge Graph State
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
            <div style={{ background: '#0b0f19', padding: '12px', borderRadius: '6px', textAlign: 'center' }}>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#38bdf8' }}>{graphSummary?.node_count || 0}</div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Total Nodes</div>
            </div>
            <div style={{ background: '#0b0f19', padding: '12px', borderRadius: '6px', textAlign: 'center' }}>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: '#a78bfa' }}>{graphSummary?.edge_count || 0}</div>
              <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Relationships</div>
            </div>
          </div>
          <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
            Unified graph links discovered assets, endpoints, parameters, findings, and evidence references.
          </div>
        </div>

        {/* Security Hypotheses */}
        <div style={{ background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#f8fafc', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Compass size={18} className="text-amber-400" /> Security Hypotheses ({hypotheses.length})
          </h2>
          {hypotheses.length === 0 ? (
            <div style={{ color: '#94a3b8', fontSize: '0.85rem' }}>No open hypotheses active.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', maxHeight: '320px', overflowY: 'auto' }}>
              {hypotheses.map((h) => (
                <div key={h.id} style={{ background: '#0b0f19', padding: '12px', borderRadius: '6px', borderLeft: '3px solid #f59e0b' }}>
                  <div style={{ color: '#f8fafc', fontSize: '0.85rem', fontWeight: '500', marginBottom: '4px' }}>{h.hypothesis}</div>
                  <div style={{ display: 'flex', gap: '8px', fontSize: '0.7rem' }}>
                    <span style={{ color: '#38bdf8', background: 'rgba(56,189,248,0.1)', padding: '2px 6px', borderRadius: '4px' }}>{h.confidence} Confidence</span>
                    <span style={{ color: h.required_approval ? '#f87171' : '#4ade80' }}>
                      {h.required_approval ? 'Approval Required' : 'Autonomous Validation Safe'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Proactive Security Insights */}
      <div style={{ marginTop: '24px', background: '#131c2e', border: '1px solid #1e293b', borderRadius: '8px', padding: '20px' }}>
        <h2 style={{ fontSize: '1.1rem', fontWeight: '600', color: '#f8fafc', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Lightbulb size={18} className="text-yellow-400" /> Proactive Security Insights ({insights.length})
        </h2>
        {insights.length === 0 ? (
          <div style={{ color: '#94a3b8', fontSize: '0.85rem' }}>No insights identified yet.</div>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '16px' }}>
            {insights.map((ins) => (
              <div key={ins.id} style={{ background: '#0b0f19', padding: '14px', borderRadius: '6px', border: '1px solid #223049' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 'bold', color: ins.severity === 'HIGH' ? '#f87171' : '#f59e0b' }}>
                    {ins.severity} • {ins.type}
                  </span>
                  <span style={{ fontSize: '0.7rem', color: '#94a3b8' }}>{ins.confidence}</span>
                </div>
                <div style={{ color: '#f8fafc', fontWeight: '600', fontSize: '0.9rem', marginBottom: '6px' }}>{ins.title}</div>
                <p style={{ color: '#cbd5e1', fontSize: '0.8rem', lineHeight: '1.4', marginBottom: '8px' }}>{ins.description}</p>
                {ins.reasoning_summary && (
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8', borderTop: '1px solid #1e293b', paddingTop: '6px' }}>
                    Reasoning: {ins.reasoning_summary}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
