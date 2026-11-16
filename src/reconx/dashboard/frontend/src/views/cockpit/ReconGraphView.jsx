import React, { useState, useEffect, useRef } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { Network, ZoomIn, ZoomOut, RotateCcw, Filter } from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function ReconGraphView({ activeProject, onNavigate, onSelectEntity }) {
  const fgRef = useRef();
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [selectedNode, setSelectedNode] = useState(null);
  const [filterType, setFilterType] = useState('ALL');

  const projectId = activeProject?.id;

  useEffect(() => {
    let isMounted = true;
    async function loadGraph() {
      if (!projectId) return;
      try {
        const res = await apiFetch(`/api/v1/cockpit/target/${projectId}/summary`);
        if (res.ok && isMounted) {
          const data = await res.json();
          const nodes = [];
          const links = [];

          const rootId = `domain_${data.project.name || 'target'}`;
          nodes.push({ id: rootId, name: data.project.name || 'target', type: 'domain', val: 8 });

          (data.attack_surface_tree?.[0]?.subdomains || []).forEach((sub, sIdx) => {
            const subId = `sub_${sub.name}`;
            nodes.push({ id: subId, name: sub.name, type: 'subdomain', val: 5 });
            links.push({ source: rootId, target: subId });

            (sub.ports || []).forEach((p) => {
              const portId = `port_${sub.name}_${p}`;
              nodes.push({ id: portId, name: `:${p}`, type: 'port', val: 3 });
              links.push({ source: subId, target: portId });
            });

            (sub.endpoints || []).forEach((ep) => {
              const epId = `ep_${sub.name}_${ep.path}`;
              nodes.push({ 
                id: epId, 
                name: ep.path, 
                type: 'endpoint', 
                method: ep.method, 
                auth_required: ep.auth_required,
                val: 4 
              });
              links.push({ source: subId, target: epId });
            });
          });

          setGraphData({ nodes, links });
        }
      } catch (err) {
        console.error('Failed to load recon graph', err);
      }
    }
    loadGraph();
    return () => { isMounted = false; };
  }, [projectId]);

  const handleNodeClick = (node) => {
    setSelectedNode(node);
    if (fgRef.current) {
      fgRef.current.centerAt(node.x, node.y, 800);
      fgRef.current.zoom(2.5, 800);
    }
  };

  const handleZoomIn = () => {
    if (fgRef.current) fgRef.current.zoom(fgRef.current.zoom() * 1.3, 400);
  };

  const handleZoomOut = () => {
    if (fgRef.current) fgRef.current.zoom(fgRef.current.zoom() / 1.3, 400);
  };

  const handleResetZoom = () => {
    if (fgRef.current) {
      fgRef.current.zoomToFit(600);
    }
  };

  const filteredNodes = graphData.nodes.filter(n => {
    if (filterType === 'ALL') return true;
    if (filterType === 'SUBDOMAINS') return n.type === 'subdomain' || n.type === 'domain';
    if (filterType === 'ENDPOINTS') return n.type === 'endpoint';
    if (filterType === 'PORTS') return n.type === 'port';
    return true;
  });

  const filteredLinks = graphData.links.filter(l => {
    const sId = typeof l.source === 'object' ? l.source.id : l.source;
    const tId = typeof l.target === 'object' ? l.target.id : l.target;
    return filteredNodes.some(n => n.id === sId) && filteredNodes.some(n => n.id === tId);
  });

  return (
    <div className="recon-graph-container">
      {/* Graph Toolbar */}
      <div className="graph-toolbar">
        <div className="graph-title-row">
          <Network size={16} className="text-cyan" />
          <span className="graph-title font-bold">RECON RELATIONSHIP GRAPH</span>
          <span className="text-xs text-muted">
            {filteredNodes.length} nodes • {filteredLinks.length} relationships
          </span>
        </div>

        <div className="graph-filters">
          {['ALL', 'SUBDOMAINS', 'ENDPOINTS', 'PORTS'].map((f) => (
            <button
              key={f}
              className={`graph-filter-btn ${filterType === f ? 'active' : ''}`}
              onClick={() => setFilterType(f)}
            >
              {f}
            </button>
          ))}
        </div>

        <div className="graph-zoom-controls">
          <button className="btn-icon" onClick={handleZoomIn} title="Zoom In">
            <ZoomIn size={15} />
          </button>
          <button className="btn-icon" onClick={handleZoomOut} title="Zoom Out">
            <ZoomOut size={15} />
          </button>
          <button className="btn-icon" onClick={handleResetZoom} title="Fit to View">
            <RotateCcw size={15} />
          </button>
        </div>
      </div>

      {/* Force Graph Canvas */}
      <div className="graph-canvas-wrapper">
        <ForceGraph2D
          ref={fgRef}
          graphData={{ nodes: filteredNodes, links: filteredLinks }}
          backgroundColor="#080c16"
          nodeColor={(n) => {
            if (n.type === 'domain') return '#38bdf8';
            if (n.type === 'subdomain') return '#34d399';
            if (n.type === 'port') return '#f59e0b';
            if (n.type === 'endpoint') return n.auth_required ? '#ec4899' : '#a855f7';
            return '#64748b';
          }}
          nodeLabel={(n) => `${n.type.toUpperCase()}: ${n.name}`}
          linkColor={() => 'rgba(56, 189, 248, 0.25)'}
          linkWidth={1.5}
          onNodeClick={handleNodeClick}
          cooldownTicks={100}
        />

        {/* Selected Node Inspector Drawer */}
        {selectedNode && (
          <div className="graph-node-drawer">
            <div className="drawer-header">
              <span className="text-xs text-muted uppercase">{selectedNode.type}</span>
              <button className="btn-close-drawer" onClick={() => setSelectedNode(null)}>✕</button>
            </div>
            <h3 className="drawer-title font-mono text-cyan">{selectedNode.name}</h3>
            {selectedNode.type === 'endpoint' && (
              <div style={{ marginTop: '12px' }}>
                <button
                  className="btn btn-primary text-xs"
                  onClick={() => {
                    if (onSelectEntity) onSelectEntity(selectedNode);
                    onNavigate('research');
                  }}
                >
                  Investigate in Research Cockpit
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
