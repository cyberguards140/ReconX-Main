import React, { useState, useEffect, useRef } from 'react';
import { Terminal, Trash2, ArrowDown, ShieldAlert, Cpu } from 'lucide-react';
import { getToken } from '../api/client';

export default function LiveTerminalView({ scanId }) {
  const [logs, setLogs] = useState([]);
  const [autoScroll, setAutoScroll] = useState(true);
  const [connected, setConnected] = useState(false);
  const terminalEndRef = useRef(null);

  useEffect(() => {
    const isFile = typeof window !== 'undefined' && window.location.protocol === 'file:';
    const wsProtocol = isFile ? 'ws:' : (window.location.protocol === 'https:' ? 'wss:' : 'ws:');
    const wsHost = isFile || !window.location.host ? '127.0.0.1:8000' : window.location.host;
    const token = getToken();
    const tokenQuery = token ? `?token=${encodeURIComponent(token)}` : '';
    const wsUrl = scanId 
      ? `${wsProtocol}//${wsHost}/ws/scans/${scanId}${tokenQuery}`
      : `${wsProtocol}//${wsHost}/ws${tokenQuery}`;

    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      setConnected(true);
      setLogs((prev) => [
        ...prev,
        {
          stream: 'system',
          line: `[CONNECTED] WebSocket connected to ReconX event bus (${scanId ? 'Scan: ' + scanId.slice(0, 8) : 'Global Stream'})...`,
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.event === 'job.output' && msg.data) {
          setLogs((prev) => [
            ...prev,
            {
              stream: msg.data.stream || 'stdout',
              line: msg.data.line,
              timestamp: msg.data.timestamp ? msg.data.timestamp.slice(11, 19) : new Date().toLocaleTimeString(),
              jobId: msg.data.job_id,
            },
          ]);
        } else if (msg.event === 'asset.discovered') {
          setLogs((prev) => [
            ...prev,
            {
              stream: 'discovery',
              line: `[ASSET DISCOVERED] [${msg.data.asset?.type?.toUpperCase()}] ${msg.data.asset?.value} (via ${msg.data.asset?.source})`,
              timestamp: new Date().toLocaleTimeString(),
            },
          ]);
        } else if (msg.event === 'finding.discovered') {
          setLogs((prev) => [
            ...prev,
            {
              stream: 'finding',
              line: `[FINDING DISCOVERED] [${msg.data.finding?.severity?.toUpperCase()}] ${msg.data.finding?.title}`,
              timestamp: new Date().toLocaleTimeString(),
            },
          ]);
        } else if (msg.event === 'job.status') {
          setLogs((prev) => [
            ...prev,
            {
              stream: 'system',
              line: `[JOB ${msg.data.status}] Job ${msg.data.job_id?.slice(0, 8)}: ${msg.data.status}`,
              timestamp: new Date().toLocaleTimeString(),
            },
          ]);
        }
      } catch (e) {
        // Raw text line
        setLogs((prev) => [
          ...prev,
          { stream: 'stdout', line: event.data, timestamp: new Date().toLocaleTimeString() },
        ]);
      }
    };

    ws.onclose = (e) => {
      setConnected(false);
      const isAuthError = e.code === 1008;
      setLogs((prev) => [
        ...prev,
        {
          stream: isAuthError ? 'stderr' : 'system',
          line: isAuthError 
            ? `[AUTH ERROR] WebSocket connection rejected (WS 1008 Policy Violation): ${e.reason || 'Unauthorized or expired session'}.`
            : '[DISCONNECTED] WebSocket connection closed.',
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
    };

    return () => {
      ws.close();
    };
  }, [scanId]);

  useEffect(() => {
    if (autoScroll && terminalEndRef.current) {
      terminalEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs, autoScroll]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h2>Live Orchestration Terminal</h2>
          <p className="text-sm">Real-time command stream, stdout/stderr output, and discovery events.</p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span className={connected ? "badge badge-success" : "badge badge-danger"}>
            {connected ? "LIVE WEBSOCKET" : "DISCONNECTED"}
          </span>
          <button
            className="btn btn-secondary"
            onClick={() => setAutoScroll(!autoScroll)}
            style={{ padding: '6px 12px' }}
          >
            <ArrowDown size={14} color={autoScroll ? "#38bdf8" : "#94a3b8"} /> Auto-scroll: {autoScroll ? "ON" : "OFF"}
          </button>
          <button
            className="btn btn-secondary"
            onClick={() => setLogs([])}
            style={{ padding: '6px 12px' }}
          >
            <Trash2 size={14} /> Clear
          </button>
        </div>
      </div>

      <div className="terminal-window">
        {logs.length === 0 ? (
          <div style={{ color: '#64748b', fontStyle: 'italic' }}>
            [Awaiting reconnaissance activity...] Launch a scan or run an individual tool to stream output here.
          </div>
        ) : (
          logs.map((log, idx) => {
            let color = '#38bdf8';
            if (log.stream === 'stderr') color = '#f87171';
            if (log.stream === 'system') color = '#eab308';
            if (log.stream === 'discovery') color = '#34d399';
            if (log.stream === 'finding') color = '#f43f5e';

            return (
              <div key={idx} style={{ marginBottom: '3px', display: 'flex', gap: '8px' }}>
                <span style={{ color: '#475569', minWidth: '70px', userSelect: 'none' }}>
                  [{log.timestamp}]
                </span>
                <span style={{ color }}>{log.line}</span>
              </div>
            );
          })
        )}
        <div ref={terminalEndRef} />
      </div>
    </div>
  );
}
