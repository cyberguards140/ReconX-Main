/**
 * Unified Investigation Workspace View (Stage 370).
 *
 * Provides a persistent research workspace connecting Horizon's
 * assets, operations, findings, evidence, notes, conclusions, and reports.
 *
 * Stage Identifier: HZN-370-UNIFIED-INVESTIGATION-WORKSPACE
 * Safety Invariant: HZN-370-SAFE-INVESTIGATION-INTEGRITY
 */

import React, { useState, useEffect } from 'react';
import {
  FolderSearch,
  Plus,
  Search,
  Filter,
  RefreshCw,
  Clock,
  Shield,
  Bug,
  Database,
  Terminal,
  FileText,
  AlertCircle,
} from 'lucide-react';
import { fetchInvestigations, createInvestigation } from '../api/investigations';
import InvestigationDetailWorkspace from '../components/InvestigationDetailWorkspace';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';

const STATUS_OPTIONS = ['ALL', 'OPEN', 'IN_PROGRESS', 'AWAITING_VALIDATION', 'CONCLUDED', 'ARCHIVED'];

const STATUS_BADGE_STYLE = {
  OPEN: { bg: 'rgba(59, 130, 246, 0.15)', color: '#60a5fa' },
  IN_PROGRESS: { bg: 'rgba(245, 158, 11, 0.15)', color: '#fbbf24' },
  AWAITING_VALIDATION: { bg: 'rgba(139, 92, 246, 0.15)', color: '#a78bfa' },
  CONCLUDED: { bg: 'rgba(16, 185, 129, 0.15)', color: '#34d399' },
  ARCHIVED: { bg: 'rgba(100, 116, 139, 0.15)', color: '#94a3b8' },
};

export default function InvestigationWorkspaceView({ activeProject, initialFinding }) {
  const [investigations, setInvestigations] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedInv, setSelectedInv] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Modal State for New Investigation
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newQuestion, setNewQuestion] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newScope, setNewScope] = useState('');

  const projectId = activeProject?.id;

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchInvestigations({
        projectId: projectId || undefined,
        status: statusFilter === 'ALL' ? undefined : statusFilter,
        search: searchQuery.trim() || undefined,
        limit: 100,
      });

      const items = res.items || [];
      setInvestigations(items);
      setTotalCount(res.total || items.length);

      // Auto-select first item or maintain selection
      if (items.length > 0) {
        if (!selectedInv || !items.some(i => i.investigation_id === selectedInv.investigation_id)) {
          setSelectedInv(items[0]);
        } else {
          const fresh = items.find(i => i.investigation_id === selectedInv.investigation_id);
          setSelectedInv(fresh || items[0]);
        }
      } else {
        setSelectedInv(null);
      }
    } catch (err) {
      console.error('[Stage 370] Failed to load investigations', err);
      setError('Failed to refresh investigation workspace list.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [projectId, statusFilter]);

  // Handle incoming pivot with initialFinding
  useEffect(() => {
    if (initialFinding) {
      setNewTitle(`Investigation: ${initialFinding.title || initialFinding.finding_id}`);
      setNewQuestion(`Is ${initialFinding.affected_endpoint || initialFinding.affected_asset} exploitable via ${initialFinding.category || 'observed vector'}?`);
      setNewDesc(`Originating from candidate finding ${initialFinding.finding_id}.`);
      setNewScope(initialFinding.affected_asset ? `INCLUDE ${initialFinding.affected_asset}` : '');
      setShowCreateModal(true);
    }
  }, [initialFinding]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadData();
  };

  const handleCreateSubmit = async (e) => {
    e.preventDefault();
    if (!newTitle.trim() || !newQuestion.trim()) return;

    try {
      const created = await createInvestigation({
        title: newTitle.trim(),
        question: newQuestion.trim(),
        description: newDesc.trim(),
        project_id: projectId || undefined,
        scope_reference: newScope.trim(),
        initial_finding_id: initialFinding?.id || initialFinding?.finding_id || undefined,
        initial_asset_id: initialFinding?.affected_asset || undefined,
      });

      setShowCreateModal(false);
      setNewTitle('');
      setNewQuestion('');
      setNewDesc('');
      setNewScope('');
      await loadData();
      setSelectedInv(created);
    } catch (err) {
      alert(`Error creating investigation: ${err.message}`);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 84px)', gap: '14px' }}>
      {/* Top Bar Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexShrink: 0 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <FolderSearch size={22} color="#3b82f6" />
            <h2 style={{ fontSize: '1.25rem', margin: 0 }}>Unified Investigation Workspace</h2>
            <span className="badge badge-info">Stage 370 Research Cockpit</span>
          </div>
          <span className="text-xs" style={{ color: '#94a3b8' }}>
            Cross-capability research continuity connecting Scope ↔ Assets ↔ Operations ↔ Findings ↔ Evidence ↔ Conclusions.
          </span>
        </div>

        <div style={{ display: 'flex', gap: '8px' }}>
          <button className="btn btn-secondary" onClick={loadData} title="Refresh">
            <RefreshCw size={14} /> Refresh
          </button>
          <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
            <Plus size={14} /> New Investigation
          </button>
        </div>
      </div>

      {error && <ErrorState error={error} onRetry={loadData} />}

      {/* Master-Detail Split Workspace */}
      <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: '14px', flex: 1, minHeight: 0 }}>
        {/* Left Pane: Investigations List & Search Filters */}
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          {/* Search & Filter Header */}
          <div style={{ padding: '12px', borderBottom: '1px solid rgba(255, 255, 255, 0.08)', background: 'rgba(0,0,0,0.15)' }}>
            <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '6px', marginBottom: '8px' }}>
              <div style={{ position: 'relative', flex: 1 }}>
                <Search size={14} style={{ position: 'absolute', left: '10px', top: '9px', color: '#64748b' }} />
                <input
                  type="text"
                  className="input"
                  placeholder="Search questions or assets..."
                  style={{ width: '100%', paddingLeft: '30px', fontSize: '0.8rem' }}
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>
              <button type="submit" className="btn btn-secondary btn-sm" style={{ padding: '0 10px' }}>
                Go
              </button>
            </form>

            <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <Filter size={12} color="#64748b" />
              <select
                className="input"
                style={{ flex: 1, fontSize: '0.75rem', padding: '4px 8px' }}
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
              >
                {STATUS_OPTIONS.map((st) => (
                  <option key={st} value={st}>
                    {st === 'ALL' ? 'All Lifecycle States' : st}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Investigation Items List */}
          <div style={{ flex: 1, overflowY: 'auto', padding: '8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {loading ? (
              <div style={{ padding: '24px', textAlign: 'center', color: '#64748b', fontSize: '0.85rem' }}>
                Loading investigations...
              </div>
            ) : investigations.length === 0 ? (
              <div style={{ padding: '32px 16px', textAlign: 'center', color: '#64748b', fontSize: '0.85rem' }}>
                No investigations found. Click "New Investigation" to start research.
              </div>
            ) : (
              investigations.map((inv) => {
                const isSelected = selectedInv?.investigation_id === inv.investigation_id;
                const badge = STATUS_BADGE_STYLE[inv.status] || { bg: '#334155', color: '#94a3b8' };
                return (
                  <div
                    key={inv.investigation_id}
                    onClick={() => setSelectedInv(inv)}
                    style={{
                      padding: '10px 12px',
                      borderRadius: '8px',
                      background: isSelected ? 'rgba(59, 130, 246, 0.15)' : 'rgba(255, 255, 255, 0.02)',
                      border: `1px solid ${isSelected ? '#3b82f6' : 'rgba(255, 255, 255, 0.05)'}`,
                      cursor: 'pointer',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '4px',
                      transition: 'border-color 0.15s ease',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{
                        fontSize: '0.65rem',
                        fontWeight: 700,
                        padding: '1px 6px',
                        borderRadius: '4px',
                        background: badge.bg,
                        color: badge.color,
                      }}>
                        {inv.status}
                      </span>
                      <span style={{ fontSize: '0.7rem', color: '#64748b' }}>
                        {inv.updated_at ? inv.updated_at.slice(0, 10) : ''}
                      </span>
                    </div>

                    <strong style={{
                      fontSize: '0.85rem',
                      color: isSelected ? '#60a5fa' : '#f8fafc',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                    }}>
                      {inv.title}
                    </strong>

                    <span style={{
                      fontSize: '0.75rem',
                      color: '#94a3b8',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                    }}>
                      {inv.question}
                    </span>

                    {/* Entity Count Pills */}
                    <div style={{ display: 'flex', gap: '8px', marginTop: '4px', fontSize: '0.7rem', color: '#64748b' }}>
                      <span>Assets: <strong style={{ color: '#cbd5e1' }}>{inv.linked_assets?.length || 0}</strong></span>
                      <span>Findings: <strong style={{ color: '#cbd5e1' }}>{inv.linked_findings?.length || 0}</strong></span>
                      <span>Notes: <strong style={{ color: '#cbd5e1' }}>{inv.notes?.length || 0}</strong></span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Pane: Investigation Detail & Context Workspace */}
        <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
          {selectedInv ? (
            <InvestigationDetailWorkspace
              investigation={selectedInv}
              onUpdate={loadData}
            />
          ) : (
            <EmptyState
              icon={FolderSearch}
              title="No Investigation Selected"
              message="Select an investigation from the left panel or create a new research question."
            />
          )}
        </div>
      </div>

      {/* CREATE INVESTIGATION MODAL */}
      {showCreateModal && (
        <div style={{
          position: 'fixed',
          inset: 0,
          background: 'rgba(0,0,0,0.75)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 9999,
        }}>
          <form
            onSubmit={handleCreateSubmit}
            className="glass-panel"
            style={{ width: '500px', padding: '24px', display: 'flex', flexDirection: 'column', gap: '14px' }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <FolderSearch size={20} color="#3b82f6" />
              <h3 style={{ margin: 0, fontSize: '1.2rem' }}>New Security Investigation</h3>
            </div>

            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Investigation Title (Required)</label>
              <input
                type="text"
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="e.g. Broken Object Level Authorization on Order API"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                required
              />
            </div>

            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Core Research Question / Objective (Required)</label>
              <textarea
                className="input"
                rows={2}
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="What specific security hypothesis or boundary question is being investigated?"
                value={newQuestion}
                onChange={(e) => setNewQuestion(e.target.value)}
                required
              />
            </div>

            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Authorized Scope Boundary</label>
              <input
                type="text"
                className="input"
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="e.g. INCLUDE *.target.local"
                value={newScope}
                onChange={(e) => setNewScope(e.target.value)}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Context & Initial Notes (Optional)</label>
              <textarea
                className="input"
                rows={2}
                style={{ width: '100%', marginTop: '4px' }}
                placeholder="Background context, observations, or initial findings..."
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setShowCreateModal(false)}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary btn-sm">
                Create Workspace
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
