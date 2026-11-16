import React, { useState, useEffect, useRef } from 'react';
import { 
  Search, 
  ArrowRight, 
  Command, 
  PlusCircle, 
  ShieldAlert, 
  ShieldCheck,
  Bug, 
  Play, 
  FolderSearch, 
  Award, 
  Wrench, 
  Settings, 
  Layers, 
  FileText,
  Target,
  Terminal,
  Activity,
  Scale,
  Gauge,
  X
} from 'lucide-react';
import { apiFetch } from '../api/client';

const ICON_MAP = {
  Activity,
  Target,
  ShieldCheck,
  ShieldAlert,
  Bug,
  FolderSearch,
  FileText,
  Wrench,
  Layers,
  Terminal,
  Scale,
  Gauge,
  Play,
  Award,
  Search,
};

export default function CommandPalette({
  isOpen,
  onClose,
  activeProjectId,
  onNavigate,
  onOpenNewTargetWizard,
  onOpenBugBountyModal,
  density,
  onToggleDensity,
}) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const inputRef = useRef(null);

  const staticActions = [
    {
      id: 'action_new_target',
      title: 'New Target Wizard (Workflow A)',
      subtitle: 'Create project, define scope, validate auth, and launch assessment',
      icon: PlusCircle,
      section: 'Workflows',
      handler: () => { onClose(); onOpenNewTargetWizard(); }
    },
    {
      id: 'action_bug_bounty',
      title: 'Bug Bounty Workflow',
      subtitle: 'Program -> Scope -> Hypothesis -> Evidence -> Report package',
      icon: Award,
      section: 'Workflows',
      handler: () => { onClose(); onOpenBugBountyModal(); }
    },
    {
      id: 'nav_overview',
      title: 'Go to Analyst Home',
      subtitle: 'Review attention items, risk score, change, and activity',
      icon: Layers,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('overview'); }
    },
    {
      id: 'nav_scans',
      title: 'Go to Recon Scans & Tools',
      subtitle: 'Configure multi-stage reconnaissance profiles and launch tool chains',
      icon: Play,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('scans'); }
    },
    {
      id: 'nav_bounty_hub',
      title: 'Go to Bug Bounty Hub',
      subtitle: 'Program profiles, safe harbor policies, and scope conflict evaluation',
      icon: Award,
      section: 'Bug Bounty',
      handler: () => { onClose(); onNavigate('bug_bounty_center'); }
    },
    {
      id: 'nav_bounty_queue',
      title: 'Open Research Queue ("What should I hunt?")',
      subtitle: 'Prioritized attack surface opportunities with Opportunity Scores',
      icon: Target,
      section: 'Bug Bounty',
      handler: () => { onClose(); onNavigate('bug_bounty_queue'); }
    },
    {
      id: 'nav_sec_research',
      title: 'Go to Security Research Engine',
      subtitle: 'Behavioral modeling, differential testing, BOLA/BFLA, and API analysis',
      icon: Search,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('security_research'); }
    },
    {
      id: 'nav_findings',
      title: 'Go to Findings Workspace',
      subtitle: 'Inspect observations, evidence, validation, and recommendations',
      icon: Bug,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('findings'); }
    },
    {
      id: 'nav_assessments',
      title: 'Go to Assessment Center',
      subtitle: 'Monitor active sessions, tasks, progress, and blockers',
      icon: Play,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('assessments'); }
    },
    {
      id: 'nav_investigations',
      title: 'Go to Investigation Workspace',
      subtitle: 'Context-preserving workspace: finding -> evidence -> asset -> path',
      icon: FolderSearch,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('investigations'); }
    },
    {
      id: 'nav_approvals',
      title: 'Go to Approval Center',
      subtitle: 'Review and authorize pending verification plans',
      icon: ShieldAlert,
      section: 'Operations',
      handler: () => { onClose(); onNavigate('approvals'); }
    },
    {
      id: 'nav_tools',
      title: 'Run Platform Doctor & Tool Catalog',
      subtitle: 'Audit environment health, binary wrappers, and capabilities',
      icon: Wrench,
      section: 'Operations',
      handler: () => { onClose(); onNavigate('tools'); }
    },
    {
      id: 'nav_reports',
      title: 'Generate Security Report',
      subtitle: 'Export findings, evidence, and assurance summaries',
      icon: FileText,
      section: 'Operations',
      handler: () => { onClose(); onNavigate('reports'); }
    },
    {
      id: 'nav_targets',
      title: 'Go to Target Workspace (CAP-RECON-TARGET-WS)',
      subtitle: 'Manage target domains, assets, endpoints, and scans',
      icon: Target,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('targets'); }
    },
    {
      id: 'nav_vuln_val',
      title: 'Go to Vulnerability Validation (CAP-VULN-VALIDATION-CORE)',
      subtitle: 'Safe offline confirmation and evidence-backed verification',
      icon: ShieldCheck,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('vuln_validation'); }
    },
    {
      id: 'nav_capabilities',
      title: 'Open Unified Capability Registry',
      subtitle: 'Browse 31 verified capabilities, implementation status, and coverage',
      icon: Layers,
      section: 'Capabilities',
      handler: () => { onClose(); onNavigate('capabilities'); }
    },
    {
      id: 'nav_certification',
      title: 'Go to Certification Cockpit (CAP-SYS-CERTIFICATION-RUNNER)',
      subtitle: 'Continuous automated verification against stage governance',
      icon: Award,
      section: 'Assurance',
      handler: () => { onClose(); onNavigate('certification'); }
    },
    {
      id: 'nav_policy_governance',
      title: 'Go to Policy Governance (CAP-SYS-POLICY-GOVERNANCE)',
      subtitle: 'Decision policies, change proposals, and drift prevention',
      icon: Scale,
      section: 'Governance',
      handler: () => { onClose(); onNavigate('policy_governance'); }
    },
    {
      id: 'nav_reconx_classic',
      title: 'Open ReconX Classic Console',
      subtitle: 'High-velocity classic reconnaissance workspace',
      icon: Terminal,
      section: 'Navigation',
      handler: () => { onClose(); onNavigate('reconx_classic'); }
    },
    {
      id: 'action_density',
      title: `Toggle Density Mode (Current: ${density === 'compact' ? 'Compact' : 'Comfortable'})`,
      subtitle: 'Switch between standard spacing and high-density analyst mode',
      icon: Settings,
      section: 'Preferences',
      handler: () => { onToggleDensity(); onClose(); }
    },
  ];

  // Global Keyboard Shortcut Handler
  useEffect(() => {
    const handleKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (isOpen) {
          onClose();
        } else {
          // Open triggered by parent state
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  // Focus input on open
  useEffect(() => {
    if (isOpen) {
      setQuery('');
      setSelectedIndex(0);
      setSearchResults([]);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [isOpen]);

  // Live entity and capability navigation search
  useEffect(() => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }

    const timeout = setTimeout(async () => {
      setSearching(true);
      try {
        const fetchPromises = [
          apiFetch(`/api/v1/navigation/search?q=${encodeURIComponent(query.trim())}&limit=8`).catch(() => null),
        ];

        if (activeProjectId) {
          fetchPromises.push(
            apiFetch(`/api/v1/search?project_id=${activeProjectId}&q=${encodeURIComponent(query.trim())}&limit=6`).catch(() => null)
          );
        }

        const [navRes, entRes] = await Promise.all(fetchPromises);
        const mappedResults = [];

        // 1. Process Navigation & Capability Registry Results
        if (navRes && navRes.ok) {
          const navData = await navRes.json();
          (navData || []).forEach((r) => {
            const IconComponent = ICON_MAP[r.icon_name] || Search;
            mappedResults.push({
              id: `nav_search_${r.tab_id || r.capability_id || r.title}`,
              title: r.title,
              subtitle: r.subtitle,
              icon: IconComponent,
              section: `Cockpit: ${r.section}`,
              destinationType: r.destination_type,
              handler: () => {
                onClose();
                if (r.tab_id) {
                  onNavigate(r.tab_id);
                } else if (r.capability_id) {
                  onNavigate('capabilities');
                } else {
                  onNavigate('overview');
                }
              },
            });
          });
        }

        // 2. Process Project Entities Search Results
        if (entRes && entRes.ok) {
          const entData = await entRes.json();
          (entData.results || []).forEach((r) => {
            mappedResults.push({
              id: `search_${r.id}`,
              title: r.title || r.name || r.target,
              subtitle: `${r.entity_type} • ${r.category || ''} • ${r.target || ''}`,
              icon: r.entity_type === 'FINDING' ? Bug : (r.entity_type === 'ASSET' ? Layers : Search),
              section: 'Project Entities',
              handler: () => {
                onClose();
                if (r.entity_type === 'FINDING') onNavigate('findings');
                else if (r.entity_type === 'ASSET') onNavigate('assets');
                else if (r.entity_type === 'ASSESSMENT') onNavigate('assessments');
                else if (r.entity_type === 'CAMPAIGN') onNavigate('campaigns');
                else onNavigate('overview');
              },
            });
          });
        }

        setSearchResults(mappedResults);
      } catch (err) {
        console.debug('Search error', err);
      } finally {
        setSearching(false);
      }
    }, 180);

    return () => clearTimeout(timeout);
  }, [query, activeProjectId]);

  // Filter static actions by query
  const filteredStatic = staticActions.filter(a => 
    a.title.toLowerCase().includes(query.toLowerCase()) || 
    a.subtitle.toLowerCase().includes(query.toLowerCase())
  );

  const combinedItems = [...searchResults, ...filteredStatic];

  // Keyboard navigation inside palette
  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex(prev => (prev + 1) % (combinedItems.length || 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex(prev => (prev - 1 + combinedItems.length) % (combinedItems.length || 1));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (combinedItems[selectedIndex]) {
        combinedItems[selectedIndex].handler();
      }
    } else if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
    }
  };

  if (!isOpen) return null;

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0, 0, 0, 0.75)',
      backdropFilter: 'blur(8px)',
      display: 'flex',
      alignItems: 'flex-start',
      justifyContent: 'center',
      paddingTop: '12vh',
      zIndex: 2200,
    }}
    onClick={onClose}
    >
      <div 
        className="glass-panel" 
        style={{
          width: '640px',
          maxHeight: '520px',
          display: 'flex',
          flexDirection: 'column',
          borderRadius: '12px',
          overflow: 'hidden',
          boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.7)',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Search Input Box */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
          padding: '14px 18px',
          borderBottom: '1px solid rgba(255, 255, 255, 0.1)',
          background: 'rgba(15, 23, 42, 0.9)',
        }}>
          <Search size={18} style={{ color: '#60a5fa' }} />
          <input
            ref={inputRef}
            className="input-field"
            style={{
              flex: 1,
              background: 'transparent',
              border: 'none',
              padding: 0,
              fontSize: '1rem',
              color: '#f8fafc',
              outline: 'none',
              boxShadow: 'none',
            }}
            placeholder="Type a command, action, or search entities..."
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSelectedIndex(0);
            }}
            onKeyDown={handleKeyDown}
          />
          {searching && <span className="text-xs" style={{ color: '#60a5fa' }}>Searching...</span>}
          <button className="btn btn-ghost" onClick={onClose} style={{ padding: '4px' }}>
            <X size={16} />
          </button>
        </div>

        {/* Results List */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '10px 8px' }}>
          {combinedItems.length === 0 ? (
            <div style={{ padding: '36px', textAlign: 'center', color: '#94a3b8', fontSize: '0.875rem' }}>
              No commands or entities matching "{query}"
            </div>
          ) : (
            combinedItems.map((item, idx) => {
              const Icon = item.icon;
              const isSelected = idx === selectedIndex;
              return (
                <div
                  key={item.id}
                  onClick={item.handler}
                  onMouseEnter={() => setSelectedIndex(idx)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px',
                    padding: '9px 12px',
                    borderRadius: '6px',
                    cursor: 'pointer',
                    background: isSelected ? 'rgba(59, 130, 246, 0.2)' : 'transparent',
                    borderLeft: isSelected ? '3px solid #3b82f6' : '3px solid transparent',
                    transition: 'all 0.1s ease',
                  }}
                >
                  <div style={{
                    width: '30px',
                    height: '30px',
                    borderRadius: '6px',
                    background: isSelected ? 'rgba(59, 130, 246, 0.25)' : 'rgba(255, 255, 255, 0.05)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: isSelected ? '#60a5fa' : '#94a3b8',
                  }}>
                    <Icon size={16} />
                  </div>

                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ 
                      fontSize: '0.85rem', 
                      fontWeight: isSelected ? 600 : 500, 
                      color: isSelected ? '#f8fafc' : '#e2e8f0',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}>
                      {item.title}
                    </div>
                    <div style={{ 
                      fontSize: '0.725rem', 
                      color: '#94a3b8',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}>
                      {item.subtitle}
                    </div>
                  </div>

                  <span className="badge" style={{ 
                    fontSize: '0.625rem', 
                    background: 'rgba(255,255,255,0.05)', 
                    color: '#64748b' 
                  }}>
                    {item.section}
                  </span>
                </div>
              );
            })
          )}
        </div>

        {/* Footer Hint Bar */}
        <div style={{
          padding: '8px 16px',
          borderTop: '1px solid rgba(255, 255, 255, 0.08)',
          background: 'rgba(10, 14, 25, 0.95)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          fontSize: '0.725rem',
          color: '#64748b',
        }}>
          <div>Use <kbd style={{ background: '#1e293b', padding: '1px 5px', borderRadius: '3px' }}>↑</kbd> <kbd style={{ background: '#1e293b', padding: '1px 5px', borderRadius: '3px' }}>↓</kbd> to navigate, <kbd style={{ background: '#1e293b', padding: '1px 5px', borderRadius: '3px' }}>Enter</kbd> to select</div>
          <div><kbd style={{ background: '#1e293b', padding: '1px 5px', borderRadius: '3px' }}>Esc</kbd> to close</div>
        </div>
      </div>
    </div>
  );
}
