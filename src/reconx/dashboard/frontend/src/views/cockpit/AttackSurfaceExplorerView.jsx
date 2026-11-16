import React, { useState, useEffect } from 'react';
import { 
  Network, 
  Folder, 
  FolderOpen, 
  ChevronRight, 
  ChevronDown, 
  Globe, 
  Shield, 
  Lock, 
  Unlock, 
  Code2, 
  ArrowRight, 
  Cpu, 
  ExternalLink,
  Search
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function AttackSurfaceExplorerView({
  activeProject,
  onNavigate,
  onSelectEntityForInvestigation,
}) {
  const [treeData, setTreeData] = useState([]);
  const [expandedNodes, setExpandedNodes] = useState({ 'root_0': true, 'sub_0_0': true, 'sub_0_1': true });
  const [selectedEntity, setSelectedEntity] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);

  const projectId = activeProject?.id;

  useEffect(() => {
    let isMounted = true;
    async function loadTree() {
      if (!projectId) return;
      setLoading(true);
      try {
        const res = await apiFetch(`/api/v1/cockpit/target/${projectId}/summary`);
        if (res.ok && isMounted) {
          const data = await res.json();
          if (data.attack_surface_tree && data.attack_surface_tree.length > 0) {
            setTreeData(data.attack_surface_tree);
            // Default select the first interesting endpoint
            const firstHost = data.attack_surface_tree[0]?.subdomains?.[1] || data.attack_surface_tree[0]?.subdomains?.[0];
            if (firstHost?.endpoints?.length > 0) {
              setSelectedEntity({
                ...firstHost.endpoints[0],
                host: firstHost.name,
                technologies: firstHost.technologies,
                ports: firstHost.ports,
              });
            }
          }
        }
      } catch (err) {
        console.error('Failed to load attack surface tree', err);
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    loadTree();
    return () => { isMounted = false; };
  }, [projectId]);

  const toggleNode = (nodeId) => {
    setExpandedNodes(prev => ({
      ...prev,
      [nodeId]: !prev[nodeId],
    }));
  };

  const handleSelectEndpoint = (endpoint, hostObj) => {
    setSelectedEntity({
      ...endpoint,
      host: hostObj.name,
      technologies: hostObj.technologies,
      ports: hostObj.ports,
    });
  };

  const handleSelectHost = (hostObj) => {
    setSelectedEntity({
      path: `https://${hostObj.name}`,
      method: 'HOST',
      status_code: 200,
      host: hostObj.name,
      technologies: hostObj.technologies,
      ports: hostObj.ports,
      parameters: [],
      is_api: false,
      auth_required: false,
    });
  };

  return (
    <div className="cockpit-explorer-layout">
      {/* Left Pane: Hierarchical Tree Explorer */}
      <div className="explorer-tree-pane">
        <div className="explorer-pane-header">
          <div className="explorer-pane-title">
            <Network size={16} className="text-cyan" />
            <span>Attack-Surface Hierarchy</span>
          </div>

          <div className="explorer-search-wrapper">
            <Search size={14} className="search-icon" />
            <input
              type="text"
              className="explorer-search-input"
              placeholder="Filter domains, paths, APIs..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>

        <div className="explorer-tree-scroll">
          {treeData.map((root, rIdx) => {
            const rootId = `root_${rIdx}`;
            const isRootOpen = expandedNodes[rootId];

            return (
              <div key={rootId} className="tree-root-item">
                <div 
                  className="tree-node-row root-node"
                  onClick={() => toggleNode(rootId)}
                >
                  <span className="tree-arrow">
                    {isRootOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                  </span>
                  <Globe size={15} className="text-cyan" />
                  <span className="tree-node-label font-bold">{root.name}</span>
                  <span className="tree-node-badge">{root.subdomains?.length || 0} hosts</span>
                </div>

                {isRootOpen && (
                  <div className="tree-children-container">
                    {root.subdomains?.map((sub, sIdx) => {
                      const subId = `sub_${rIdx}_${sIdx}`;
                      const isSubOpen = expandedNodes[subId];
                      const isSubSelected = selectedEntity?.host === sub.name && selectedEntity?.method === 'HOST';

                      // Filter check
                      if (searchQuery && !sub.name.toLowerCase().includes(searchQuery.toLowerCase()) &&
                          !sub.endpoints?.some(ep => ep.path.toLowerCase().includes(searchQuery.toLowerCase()))) {
                        return null;
                      }

                      return (
                        <div key={subId} className="tree-sub-item">
                          <div 
                            className={`tree-node-row host-node ${isSubSelected ? 'selected' : ''}`}
                            onClick={() => {
                              toggleNode(subId);
                              handleSelectHost(sub);
                            }}
                          >
                            <span className="tree-arrow">
                              {isSubOpen ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
                            </span>
                            <Folder size={14} className="text-amber" />
                            <span className="tree-node-label">{sub.name}</span>
                            <span className="tree-node-pill">{sub.endpoints?.length || 0} routes</span>
                          </div>

                          {isSubOpen && (
                            <div className="tree-endpoint-list">
                              {sub.endpoints?.map((ep, eIdx) => {
                                const isEpSelected = selectedEntity?.host === sub.name && selectedEntity?.path === ep.path;

                                if (searchQuery && !ep.path.toLowerCase().includes(searchQuery.toLowerCase())) {
                                  return null;
                                }

                                let methodColor = '#38bdf8';
                                if (ep.method === 'POST') methodColor = '#34d399';
                                if (ep.method === 'PUT' || ep.method === 'PATCH') methodColor = '#f59e0b';
                                if (ep.method === 'DELETE') methodColor = '#f43f5e';

                                return (
                                  <div
                                    key={eIdx}
                                    className={`tree-node-row endpoint-node ${isEpSelected ? 'selected' : ''}`}
                                    onClick={() => handleSelectEndpoint(ep, sub)}
                                  >
                                    <span 
                                      className="method-tag"
                                      style={{ color: methodColor, borderColor: `${methodColor}40` }}
                                    >
                                      {ep.method}
                                    </span>
                                    <span className="tree-endpoint-path">{ep.path}</span>
                                    {ep.auth_required && (
                                      <Lock size={12} className="text-amber" title="Requires Authentication" />
                                    )}
                                    {ep.is_api && (
                                      <span className="api-badge">API</span>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Right Pane: Entity Details & Deep Inspection */}
      <div className="explorer-detail-pane">
        {selectedEntity ? (
          <div className="entity-detail-container">
            <div className="entity-detail-header">
              <div>
                <div className="entity-host-tag">{selectedEntity.host}</div>
                <h2 className="entity-path-title">
                  {selectedEntity.method !== 'HOST' && (
                    <span className="method-pill">{selectedEntity.method}</span>
                  )}
                  {selectedEntity.path}
                </h2>
              </div>

              <button
                className="btn btn-primary"
                onClick={() => {
                  if (onSelectEntityForInvestigation) {
                    onSelectEntityForInvestigation(selectedEntity);
                  }
                  onNavigate('research');
                }}
              >
                <span>Send to Investigation</span>
                <ArrowRight size={14} />
              </button>
            </div>

            {/* Entity Attributes Grid */}
            <div className="entity-attributes-grid">
              <div className="attribute-card">
                <span className="attr-label">HTTP STATUS</span>
                <span className="attr-value text-emerald">{selectedEntity.status_code || 200} OK</span>
              </div>

              <div className="attribute-card">
                <span className="attr-label">AUTHENTICATION</span>
                <span className="attr-value">
                  {selectedEntity.auth_required ? (
                    <span className="text-amber flex items-center gap-1">
                      <Lock size={13} /> Protected
                    </span>
                  ) : (
                    <span className="text-emerald flex items-center gap-1">
                      <Unlock size={13} /> Public
                    </span>
                  )}
                </span>
              </div>

              <div className="attribute-card">
                <span className="attr-label">OPEN PORTS</span>
                <span className="attr-value text-cyan">
                  {selectedEntity.ports?.join(', ') || '80, 443'}
                </span>
              </div>

              <div className="attribute-card">
                <span className="attr-label">CLASSIFICATION</span>
                <span className="attr-value">
                  {selectedEntity.is_api ? 'REST / JSON API' : 'Web Resource'}
                </span>
              </div>
            </div>

            {/* Technologies */}
            <div className="cockpit-panel" style={{ marginTop: '20px' }}>
              <div className="panel-header">
                <div className="panel-title-wrapper">
                  <Cpu size={15} className="text-purple" />
                  <h3>Detected Technology Stack</h3>
                </div>
              </div>
              <div className="panel-body">
                <div className="tech-tags-wrapper">
                  {(selectedEntity.technologies || ['FastAPI', 'Python 3.12', 'Nginx 1.24']).map((t, idx) => (
                    <span key={idx} className="tech-badge">{t}</span>
                  ))}
                </div>
              </div>
            </div>

            {/* Parameters & Input Surface */}
            <div className="cockpit-panel" style={{ marginTop: '20px' }}>
              <div className="panel-header">
                <div className="panel-title-wrapper">
                  <Code2 size={15} className="text-cyan" />
                  <h3>Parameter & Input Surface</h3>
                </div>
              </div>
              <div className="panel-body">
                {selectedEntity.parameters?.length > 0 ? (
                  <div className="params-table">
                    <div className="params-table-header">
                      <span>PARAMETER NAME</span>
                      <span>LOCATION</span>
                      <span>SAMPLE / TYPE</span>
                    </div>
                    {selectedEntity.parameters.map((p, idx) => (
                      <div key={idx} className="params-table-row">
                        <span className="font-mono text-cyan">{p}</span>
                        <span className="text-muted">Query / JSON Body</span>
                        <span className="text-muted font-mono">string / integer</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-sm text-muted">No query or body parameters recorded for this path.</div>
                )}
              </div>
            </div>
          </div>
        ) : (
          <div className="explorer-empty-selection">
            <Network size={32} className="text-muted" />
            <p>Select any domain, host, or endpoint from the tree to inspect its attack surface details.</p>
          </div>
        )}
      </div>
    </div>
  );
}
