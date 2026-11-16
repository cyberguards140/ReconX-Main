import React, { useState, useEffect, useRef, useCallback } from 'react';
import { 
  Play, 
  Square, 
  Terminal, 
  ArrowDown, 
  Trash2, 
  CheckCircle2, 
  Clock, 
  Loader2, 
  Filter, 
  Globe, 
  Radar, 
  Wifi, 
  WifiOff,
  AlertOctagon,
  RefreshCw,
  Pause,
  PlayCircle,
  HelpCircle,
  Network,
  Layers,
  Sparkles,
  Check,
  AlertTriangle
} from 'lucide-react';
import { apiFetch, getToken } from '../../api/client';

const MAX_EVENT_BUFFER = 1000;

export default function LiveScanConsoleView({ 
  activeProject, 
  scanId = null,
  onOpenScanLauncher,
}) {
  const [activeConsoleTab, setActiveConsoleTab] = useState('STREAM'); // 'STREAM', 'TASKS', 'ASSETS', 'RELATIONSHIPS'
  
  // Recon Intelligence Engine State
  const [reconSessionId, setReconSessionId] = useState(scanId || 'recon_session_live');
  const [reconState, setReconState] = useState({
    session_id: scanId || 'recon_session_live',
    target: activeProject?.name || 'example.com',
    current_state: 'INVESTIGATING',
    progress: 75,
    discovered_assets: {},
    relationships: [],
    completed_tasks: [],
    pending_tasks: [],
    failed_tasks: [],
  });

  const [selectedTaskForExplain, setSelectedTaskForExplain] = useState(null);
  const [explainingTask, setExplainingTask] = useState(null);
  const [isEngineActionLoading, setIsEngineActionLoading] = useState(false);

  const targetDomain = activeProject?.name || 'target';

  const [telemetry, setTelemetry] = useState({
    scan_id: scanId || 'scan_active_recon',
    status: 'running',
    progress: 50,
    current_stage: 'DNS',
    current_action: activeProject?.name ? `probing ${activeProject.name}:443` : 'Ready to scan',
    stages: [
      { name: 'DNS', status: 'completed', count: 1 },
      { name: 'Subdomains', status: 'running', count: 1 },
      { name: 'HTTP', status: 'waiting', count: 0 },
      { name: 'Ports', status: 'waiting', count: 0 },
      { name: 'Technologies', status: 'waiting', count: 0 },
      { name: 'Crawling', status: 'waiting', count: 0 },
    ],
  });

  const [logs, setLogs] = useState([
    {
      timestamp: new Date().toLocaleTimeString(),
      stream: 'system',
      line: `Live Scan Console ready for target ${targetDomain}.`,
    },
  ]);

  const [filter, setFilter] = useState('ALL');
  const [autoScroll, setAutoScroll] = useState(true);
  const [connectionStatus, setConnectionStatus] = useState('CONNECTING');
  const [cancelling, setCancelling] = useState(false);

  const terminalEndRef = useRef(null);
  const seenEventKeysRef = useRef(new Set());
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimeoutRef = useRef(null);
  const wsRef = useRef(null);
  const isMountedRef = useRef(true);

  // Synchronize when a new scan is dispatched
  useEffect(() => {
    if (scanId) {
      setReconSessionId(scanId);
      const targetName = activeProject?.name || 'target';
      setTelemetry((prev) => ({
        ...prev,
        scan_id: scanId,
        status: 'running',
        current_action: `probing ${targetName}:443`,
      }));
      setLogs([
        {
          timestamp: new Date().toLocaleTimeString(),
          stream: 'system',
          line: `[SCAN INITIALIZED] Active scan session ${scanId.slice(0, 8)} dispatched against ${targetName}.`,
        },
      ]);
    }
  }, [scanId, activeProject?.name]);

  useEffect(() => {
    if (activeProject?.name) {
      setReconState((prev) => ({
        ...prev,
        target: activeProject.name,
      }));
    }
  }, [activeProject?.name]);

  // Deduplicated Log Insertion
  const addLog = useCallback((stream, line, customTimestamp = null) => {
    const timestamp = customTimestamp || new Date().toLocaleTimeString();
    const key = `${timestamp}_${stream}_${line}`;

    if (seenEventKeysRef.current.has(key)) return;

    seenEventKeysRef.current.add(key);
    if (seenEventKeysRef.current.size > 2500) {
      const arr = Array.from(seenEventKeysRef.current);
      seenEventKeysRef.current = new Set(arr.slice(-1500));
    }

    setLogs((prev) => {
      const next = [...prev, { timestamp, stream, line }];
      if (next.length > MAX_EVENT_BUFFER) return next.slice(-MAX_EVENT_BUFFER);
      return next;
    });
  }, []);

  // Fetch Recon State & Telemetry
  const fetchReconState = useCallback(async () => {
    if (!reconSessionId) return;
    try {
      const res = await apiFetch(`/api/v1/recon/${reconSessionId}/state`);
      if (res.ok && isMountedRef.current) {
        const data = await res.json();
        setReconState(data);
      }
    } catch (err) {}
  }, [reconSessionId]);

  // Fetch Cockpit Scan Telemetry
  const fetchScanTelemetry = useCallback(async () => {
    const idToFetch = scanId || reconSessionId;
    if (!idToFetch) return;
    try {
      const res = await apiFetch(`/api/v1/cockpit/scan/${idToFetch}/telemetry`);
      if (res.ok && isMountedRef.current) {
        const data = await res.json();
        setTelemetry((prev) => ({
          ...prev,
          ...data,
        }));
        if (data.events && Array.isArray(data.events)) {
          data.events.forEach((ev) => {
            addLog(ev.stream || 'discovery', ev.message, ev.timestamp);
          });
        }
      }
    } catch (err) {}
  }, [scanId, reconSessionId, addLog]);

  // Periodic polling for Recon State and Telemetry
  useEffect(() => {
    fetchReconState();
    fetchScanTelemetry();
    const timer = setInterval(() => {
      fetchReconState();
      fetchScanTelemetry();
    }, 3000);
    return () => clearInterval(timer);
  }, [fetchReconState, fetchScanTelemetry]);

  // WebSocket Connection
  const connectWebSocket = useCallback(() => {
    if (!isMountedRef.current) return;
    if (wsRef.current) {
      try { wsRef.current.close(); } catch (_) {}
    }

    const isFile = typeof window !== 'undefined' && window.location.protocol === 'file:';
    const wsProtocol = isFile ? 'ws:' : (window.location.protocol === 'https:' ? 'wss:' : 'ws:');
    const wsHost = isFile || !window.location.host ? '127.0.0.1:8000' : window.location.host;
    const token = getToken();
    const tokenQuery = token ? `?token=${encodeURIComponent(token)}` : '';
    const wsUrl = scanId 
      ? `${wsProtocol}//${wsHost}/ws/scans/${scanId}${tokenQuery}`
      : `${wsProtocol}//${wsHost}/ws${tokenQuery}`;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        if (!isMountedRef.current) return;
        reconnectAttemptsRef.current = 0;
        setConnectionStatus('CONNECTED');
        addLog('system', `[CONNECTED] Event bus active (${scanId ? 'Scan: ' + scanId.slice(0, 8) : 'Global Stream'}).`);
      };

      ws.onmessage = (event) => {
        if (!isMountedRef.current) return;
        try {
          const msg = JSON.parse(event.data);
          if (msg.event === 'stage.update' && msg.data) {
            setTelemetry((prev) => ({ ...prev, ...msg.data }));
          } else if (msg.event === 'action.update' && msg.data) {
            setTelemetry((prev) => ({ ...prev, current_action: msg.data.action }));
          } else if (msg.event === 'job.output' && msg.data) {
            addLog(msg.data.stream || 'stdout', msg.data.line, msg.data.timestamp ? msg.data.timestamp.slice(11, 19) : null);
          } else if (msg.event === 'asset.discovered') {
            addLog('discovery', `Discovered ${msg.data.asset?.type?.toUpperCase()}: ${msg.data.asset?.value}`);
            fetchReconState();
          } else if (msg.event === 'scan.cancelled') {
            setTelemetry((prev) => ({ ...prev, status: 'cancelled' }));
            addLog('system', '[CANCELLED] Scan execution halted by operator.');
          }
        } catch (e) {
          addLog('stdout', event.data);
        }
      };

      ws.onclose = () => {
        if (!isMountedRef.current) return;
        setConnectionStatus('RECONNECTING');
        const attempts = reconnectAttemptsRef.current++;
        const delay = Math.min(1000 * Math.pow(1.5, attempts), 15000);
        if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = setTimeout(() => {
          if (isMountedRef.current) connectWebSocket();
        }, delay);
      };

      ws.onerror = () => {
        if (wsRef.current) try { wsRef.current.close(); } catch (_) {}
      };
    } catch (e) {
      setConnectionStatus('OFFLINE');
    }
  }, [scanId, addLog, fetchReconState]);

  useEffect(() => {
    isMountedRef.current = true;
    connectWebSocket();
    return () => {
      isMountedRef.current = false;
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (wsRef.current) try { wsRef.current.close(); } catch (_) {}
    };
  }, [connectWebSocket]);

  // Auto-scroll terminal
  useEffect(() => {
    if (autoScroll && terminalEndRef.current && activeConsoleTab === 'STREAM') {
      terminalEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs, autoScroll, activeConsoleTab]);

  // Recon Session Control Actions
  const handleStartRecon = async () => {
    setIsEngineActionLoading(true);
    const targetName = activeProject?.name || reconState.target || 'example.com';
    try {
      const res = await apiFetch('/api/v1/recon/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: activeProject?.id || 'default',
          target: targetName,
          profile: 'STANDARD',
          max_iterations: 5,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setReconSessionId(data.session_id);
        setTelemetry((prev) => ({
          ...prev,
          scan_id: data.session_id,
          status: 'running',
          current_action: `probing ${targetName}:443`,
        }));
        addLog('system', `[RECON INITIALIZED] Session ${data.session_id} launched against ${targetName} in adaptive mode.`);
        fetchReconState();
        fetchScanTelemetry();
      }
    } catch (err) {
      addLog('stderr', `[ERROR] Failed to start recon: ${err.message}`);
    } finally {
      setIsEngineActionLoading(false);
    }
  };

  const handlePauseRecon = async () => {
    if (!reconSessionId) return;
    setIsEngineActionLoading(true);
    try {
      const res = await apiFetch(`/api/v1/recon/${reconSessionId}/pause`, { method: 'POST' });
      if (res.ok) {
        addLog('system', `[RECON PAUSED] Session ${reconSessionId} execution paused.`);
        fetchReconState();
      }
    } catch (err) {
      addLog('stderr', `[ERROR] Failed to pause recon: ${err.message}`);
    } finally {
      setIsEngineActionLoading(false);
    }
  };

  const handleResumeRecon = async () => {
    if (!reconSessionId) return;
    setIsEngineActionLoading(true);
    try {
      const res = await apiFetch(`/api/v1/recon/${reconSessionId}/resume`, { method: 'POST' });
      if (res.ok) {
        addLog('system', `[RECON RESUMED] Session ${reconSessionId} resumed from checkpoint.`);
        fetchReconState();
      }
    } catch (err) {
      addLog('stderr', `[ERROR] Failed to resume recon: ${err.message}`);
    } finally {
      setIsEngineActionLoading(false);
    }
  };

  const handleExplainTask = async (taskId) => {
    try {
      const res = await apiFetch(`/api/v1/recon/${reconSessionId}/explain/${taskId}`);
      if (res.ok) {
        const data = await res.json();
        setExplainingTask(data);
      }
    } catch (err) {}
  };

  const allTasks = [
    ...(reconState.pending_tasks || []),
    ...(reconState.completed_tasks || []),
    ...(reconState.failed_tasks || []),
  ];

  const assetsList = Object.values(reconState.discovered_assets || {});

  const isReconPaused = reconState.current_state === 'PAUSED';
  const isReconRunning = ['DISCOVERING', 'CORRELATING', 'PRIORITIZING', 'INVESTIGATING'].includes(reconState.current_state);

  return (
    <div className="cockpit-live-console">
      {/* Console Top Bar */}
      <div className="console-top-bar">
        <div className="console-title-group">
          <div className="console-indicator-badge">
            <span className="live-radar-icon">
              <Radar size={18} className={`text-cyan ${isReconRunning ? 'animate-spin-slow' : ''}`} />
            </span>
            <h2 className="console-title">
              RECON INTELLIGENCE ENGINE
            </h2>
            <span className={`px-2 py-0.5 text-xs font-mono rounded ${
              reconState.current_state === 'PAUSED' ? 'bg-amber-900/50 text-amber-300 border border-amber-500/40' :
              reconState.current_state === 'COMPLETED' ? 'bg-emerald-900/50 text-emerald-300 border border-emerald-500/40' :
              'bg-cyan-900/50 text-cyan-300 border border-cyan-500/40'
            }`}>
              {reconState.current_state || 'READY'}
            </span>
          </div>
          <span className="console-scan-id">
            Target: {activeProject?.name || reconState.target || 'example.com'} • Session: {reconSessionId}
          </span>
        </div>

        <div className="console-controls">
          <div className={`connection-pill ${connectionStatus === 'CONNECTED' ? 'connected' : 'offline'}`}>
            {connectionStatus === 'CONNECTED' ? <Wifi size={13} /> : <WifiOff size={13} />}
            <span>{connectionStatus}</span>
          </div>

          {/* Recon Engine Lifecycle Controls */}
          {isReconRunning && (
            <button 
              className="btn btn-secondary text-xs" 
              onClick={handlePauseRecon}
              disabled={isEngineActionLoading}
              title="Pause Recon Session"
            >
              <Pause size={13} />
              <span>Pause</span>
            </button>
          )}

          {isReconPaused && (
            <button 
              className="btn btn-secondary text-xs text-emerald-400 border-emerald-500/40" 
              onClick={handleResumeRecon}
              disabled={isEngineActionLoading}
              title="Resume Recon Session"
            >
              <PlayCircle size={13} />
              <span>Resume</span>
            </button>
          )}

          <button 
            className="btn btn-primary text-xs" 
            onClick={handleStartRecon}
            disabled={isEngineActionLoading}
            title="Launch New Recon Session"
          >
            <Play size={13} fill="currentColor" />
            <span>Start Recon</span>
          </button>
        </div>
      </div>

      {/* Sub-navigation Tabs: Stream vs Tasks vs Assets vs Relationships */}
      <div className="flex items-center gap-2 px-4 py-2 border-b border-slate-800 bg-slate-950/40 text-xs font-mono">
        <button
          className={`px-3 py-1.5 rounded transition-colors flex items-center gap-1.5 ${
            activeConsoleTab === 'STREAM' ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/50' : 'text-slate-400 hover:text-slate-200'
          }`}
          onClick={() => setActiveConsoleTab('STREAM')}
        >
          <Terminal size={13} />
          <span>Live Stream ({logs.length})</span>
        </button>

        <button
          className={`px-3 py-1.5 rounded transition-colors flex items-center gap-1.5 ${
            activeConsoleTab === 'TASKS' ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/50' : 'text-slate-400 hover:text-slate-200'
          }`}
          onClick={() => setActiveConsoleTab('TASKS')}
        >
          <Sparkles size={13} />
          <span>Intelligent Tasks ({allTasks.length})</span>
        </button>

        <button
          className={`px-3 py-1.5 rounded transition-colors flex items-center gap-1.5 ${
            activeConsoleTab === 'ASSETS' ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/50' : 'text-slate-400 hover:text-slate-200'
          }`}
          onClick={() => setActiveConsoleTab('ASSETS')}
        >
          <Globe size={13} />
          <span>Correlated Assets ({assetsList.length})</span>
        </button>

        <button
          className={`px-3 py-1.5 rounded transition-colors flex items-center gap-1.5 ${
            activeConsoleTab === 'RELATIONSHIPS' ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/50' : 'text-slate-400 hover:text-slate-200'
          }`}
          onClick={() => setActiveConsoleTab('RELATIONSHIPS')}
        >
          <Network size={13} />
          <span>Relationships ({reconState.relationships?.length || 0})</span>
        </button>
      </div>

      {/* Main Content Area based on Selected Tab */}
      {activeConsoleTab === 'STREAM' && (
        <>
          {/* Progress Bar Display */}
          <div className="console-progress-container">
            <div className="progress-header">
              <span className="progress-label">Adaptive Recon Progression</span>
              <span className="progress-percentage">{telemetry.progress}%</span>
            </div>
            <div className="progress-bar-track">
              <div 
                className="progress-bar-fill" 
                style={{ width: `${telemetry.progress}%` }}
              />
            </div>
          </div>

          {/* Sub-Stage Counters */}
          <div className="console-stages-grid">
            {telemetry.stages.map((stg) => (
              <div key={stg.name} className={`stage-card ${stg.status === 'completed' ? 'stage-completed' : stg.status === 'running' ? 'stage-running' : 'stage-waiting'}`}>
                <div className="stage-card-top">
                  <span className="stage-name">{stg.name}</span>
                  {stg.status === 'completed' ? <CheckCircle2 size={15} className="text-emerald" /> : 
                   stg.status === 'running' ? <Loader2 size={15} className="animate-spin text-cyan" /> :
                   <Clock size={15} className="text-muted" />}
                </div>
                <div className="stage-card-bottom">
                  <span className="stage-count">
                    {stg.status === 'completed' ? `✓ ${stg.count} discovered` : 
                     stg.status === 'running' ? `◉ scanning (${stg.count})` : '◌ waiting'}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {/* CURRENT ACTION Banner */}
          <div className="current-action-banner">
            <span className="current-action-label">CURRENT ACTION</span>
            <span className="current-action-arrow">→</span>
            <span className="current-action-text">{telemetry.current_action}</span>
          </div>

          {/* Live Event Stream Terminal */}
          <div className="console-terminal-wrapper">
            <div className="terminal-header-bar">
              <div className="terminal-header-title">
                <Terminal size={14} className="text-cyan" />
                <span>EVENT STREAM ({logs.length}/{MAX_EVENT_BUFFER})</span>
              </div>

              <div className="terminal-filters">
                {['ALL', 'DISCOVERY', 'FINDINGS', 'SYSTEM', 'ERRORS'].map((f) => (
                  <button
                    key={f}
                    className={`terminal-filter-btn ${filter === f ? 'active' : ''}`}
                    onClick={() => setFilter(f)}
                  >
                    {f}
                  </button>
                ))}
              </div>

              <div className="terminal-actions">
                <button
                  className="terminal-action-btn"
                  onClick={() => setAutoScroll(!autoScroll)}
                  title="Toggle Auto-Scroll"
                >
                  <ArrowDown size={13} color={autoScroll ? '#38bdf8' : '#64748b'} />
                  <span>{autoScroll ? 'Scroll: ON' : 'Scroll: OFF'}</span>
                </button>
                <button
                  className="terminal-action-btn"
                  onClick={() => {
                    setLogs([]);
                    seenEventKeysRef.current.clear();
                  }}
                  title="Clear Event Stream"
                >
                  <Trash2 size={13} />
                  <span>Clear</span>
                </button>
              </div>
            </div>

            <div className="terminal-body">
              {logs.map((log, idx) => (
                <div key={idx} className="terminal-log-line">
                  <span className="log-timestamp">{log.timestamp}</span>
                  <span className="log-stream-indicator" style={{ color: log.stream === 'discovery' ? '#34d399' : log.stream === 'finding' ? '#f43f5e' : log.stream === 'system' ? '#eab308' : '#38bdf8' }}>
                    {log.stream.toUpperCase()}
                  </span>
                  <span className="log-text">{log.line}</span>
                </div>
              ))}
              <div ref={terminalEndRef} />
            </div>
          </div>
        </>
      )}

      {/* INTELLIGENT TASKS TAB */}
      {activeConsoleTab === 'TASKS' && (
        <div className="p-4 overflow-y-auto max-h-[600px]">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">
              Deterministic Task Queue & Priorities ({allTasks.length})
            </h3>
            <span className="text-xs text-slate-400">
              Tasks adaptively selected to reduce uncertainty
            </span>
          </div>

          <div className="space-y-2">
            {allTasks.length === 0 ? (
              <div className="text-center py-12 text-slate-500 font-mono text-xs">
                No active tasks in queue. Click "Start Recon" to generate next investigation steps.
              </div>
            ) : (
              allTasks.map((t) => {
                const isCrit = t.priority_level === 'CRITICAL';
                const isHigh = t.priority_level === 'HIGH';
                const isDone = t.status === 'COMPLETED';
                const isBlocked = t.status === 'BLOCKED';

                return (
                  <div 
                    key={t.id} 
                    className="p-3 bg-slate-900/60 border border-slate-800 rounded-lg flex items-center justify-between hover:border-slate-700 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <span className={`px-2 py-0.5 text-xs font-mono rounded font-semibold ${
                        isCrit ? 'bg-red-950 text-red-300 border border-red-800/60' :
                        isHigh ? 'bg-amber-950 text-amber-300 border border-amber-800/60' :
                        'bg-slate-800 text-slate-300'
                      }`}>
                        {t.priority_level} ({t.priority_score})
                      </span>

                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-medium text-slate-200">{t.task_type}</span>
                          <span className="text-xs font-mono text-cyan-400">→ {t.target}</span>
                        </div>
                        <p className="text-xs text-slate-400 mt-0.5">
                          {t.reason && t.reason[0] ? t.reason[0] : 'Scheduled investigation'}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-0.5 text-xs rounded font-mono ${
                        isDone ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/60' :
                        isBlocked ? 'bg-rose-950 text-rose-400 border border-rose-800/60' :
                        t.status === 'RUNNING' ? 'bg-cyan-950 text-cyan-400 animate-pulse' :
                        'bg-slate-800 text-slate-400'
                      }`}>
                        {t.status}
                      </span>

                      <button
                        className="px-2 py-1 text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 rounded border border-slate-700 flex items-center gap-1"
                        onClick={() => handleExplainTask(t.id)}
                        title="View Explainability"
                      >
                        <HelpCircle size={12} />
                        <span>Explain</span>
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* CORRELATED ASSETS TAB */}
      {activeConsoleTab === 'ASSETS' && (
        <div className="p-4 overflow-y-auto max-h-[600px]">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">
              Correlated Observations & Provenance ({assetsList.length})
            </h3>
            <span className="text-xs text-slate-400">
              Deduplicated canonical records retaining all discovery sources
            </span>
          </div>

          <div className="space-y-2">
            {assetsList.length === 0 ? (
              <div className="text-center py-12 text-slate-500 font-mono text-xs">
                No observations recorded yet.
              </div>
            ) : (
              assetsList.map((asset) => (
                <div 
                  key={asset.id} 
                  className="p-3 bg-slate-900/60 border border-slate-800 rounded-lg flex items-center justify-between"
                >
                  <div className="flex items-center gap-3">
                    <span className="px-2 py-0.5 text-xs font-mono uppercase rounded bg-slate-800 text-cyan-400 border border-slate-700">
                      {asset.asset_type}
                    </span>
                    <div>
                      <div className="font-mono text-sm font-medium text-slate-100">
                        {asset.normalized_value}
                      </div>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-slate-400">
                          Sources: {asset.sources ? asset.sources.join(', ') : asset.source}
                        </span>
                        <span className={`px-1.5 py-0.2 text-[10px] font-mono rounded ${
                          asset.novelty === 'NEW' ? 'bg-emerald-950 text-emerald-300 border border-emerald-700/50' :
                          asset.novelty === 'CHANGED' ? 'bg-amber-950 text-amber-300 border border-amber-700/50' :
                          'bg-slate-800 text-slate-400'
                        }`}>
                          {asset.novelty || 'NEW'}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="text-right">
                    <div className="flex items-center gap-1 text-xs font-mono text-emerald-400 justify-end">
                      <span>Confidence: {Math.round((asset.confidence || 0.5) * 100)}%</span>
                    </div>
                    <div className="w-24 bg-slate-800 h-1.5 rounded-full mt-1 overflow-hidden">
                      <div 
                        className="bg-emerald-500 h-full rounded-full" 
                        style={{ width: `${Math.round((asset.confidence || 0.5) * 100)}%` }} 
                      />
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* RELATIONSHIPS TAB */}
      {activeConsoleTab === 'RELATIONSHIPS' && (
        <div className="p-4 overflow-y-auto max-h-[600px]">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-200">
              Asset Relationship Graph ({reconState.relationships?.length || 0})
            </h3>
            <span className="text-xs text-slate-400">
              Explicit structural links connecting perimeter infrastructure
            </span>
          </div>

          <div className="space-y-2">
            {(reconState.relationships || []).length === 0 ? (
              <div className="text-center py-12 text-slate-500 font-mono text-xs">
                No relationships mapped yet. Run reconnaissance tasks to discover connections.
              </div>
            ) : (
              (reconState.relationships || []).map((rel) => (
                <div 
                  key={rel.id} 
                  className="p-2.5 bg-slate-900/60 border border-slate-800 rounded-lg flex items-center justify-between text-xs font-mono"
                >
                  <div className="flex items-center gap-2">
                    <span className="text-slate-300">{rel.source_value}</span>
                    <span className="text-cyan-400 font-bold">―[{rel.relationship_type}]→</span>
                    <span className="text-slate-100 font-semibold">{rel.target_value}</span>
                  </div>
                  <span className="text-slate-500">
                    Conf: {rel.confidence}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Task Explainability Modal / Drawer */}
      {explainingTask && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-xl max-w-lg w-full p-5 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <HelpCircle size={18} className="text-cyan-400" />
                <h3 className="text-base font-semibold text-slate-100">Why Investigate Now?</h3>
              </div>
              <button 
                className="text-slate-400 hover:text-slate-100 text-sm font-bold"
                onClick={() => setExplainingTask(null)}
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="p-2.5 bg-slate-950 rounded border border-slate-800 font-mono">
                <div className="text-slate-400">Task: <span className="text-cyan-300">{explainingTask.task_type}</span></div>
                <div className="text-slate-400">Target: <span className="text-white">{explainingTask.target}</span></div>
                <div className="text-slate-400">Priority: <span className="text-amber-400 font-bold">{explainingTask.priority_level} ({explainingTask.priority_score})</span></div>
              </div>

              <div>
                <h4 className="font-semibold text-slate-300 mb-2">Deterministic Rationale:</h4>
                <ul className="space-y-1.5 pl-4 list-disc text-slate-300">
                  {explainingTask.explanation && explainingTask.explanation.map((item, idx) => (
                    <li key={idx}>{item}</li>
                  ))}
                </ul>
              </div>

              {explainingTask.prerequisites && explainingTask.prerequisites.length > 0 && (
                <div>
                  <h4 className="font-semibold text-slate-300 mb-1">Prerequisites:</h4>
                  <p className="text-slate-400 font-mono">{explainingTask.prerequisites.join(', ')}</p>
                </div>
              )}
            </div>

            <div className="pt-3 border-t border-slate-800 text-right">
              <button
                className="btn btn-secondary text-xs"
                onClick={() => setExplainingTask(null)}
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
