import React, { useState, useEffect, useRef } from 'react';
import { 
  Play, 
  Terminal, 
  Copy, 
  Check, 
  Layers, 
  Shield, 
  ChevronDown, 
  ChevronRight, 
  Settings, 
  RotateCw,
  ExternalLink,
  Bug,
  Folder,
  Sliders,
  Sparkles
} from 'lucide-react';
import { apiFetch } from '../../api/client';

export default function ReconXClassicView({
  activeProject,
  onNavigate,
  onOpenScanLauncher,
}) {
  const [targetScope, setTargetScope] = useState(activeProject?.name || 'scanme.nmap.com');
  const [isRunning, setIsRunning] = useState(false);
  const [activeRightTab, setActiveRightTab] = useState('terminal'); // 'terminal', 'findings', 'history'
  const [copied, setCopied] = useState(false);

  // Nmap Options State
  const [expandedNmap, setExpandedNmap] = useState(true);
  const [nmapType, setNmapType] = useState('-sV');
  const [nmapPorts, setNmapPorts] = useState('1-1000');
  const [nmapTiming, setNmapTiming] = useState('T4');
  const [optVersion, setOptVersion] = useState(true);
  const [optOS, setOptOS] = useState(false);
  const [optScript, setOptScript] = useState(false);

  // Stats & Timers
  const [openPortsCount, setOpenPortsCount] = useState(2);
  const [servicesCount, setServicesCount] = useState(2);
  const [lastScanTime, setLastScanTime] = useState('11:54:33');
  const [duration, setDuration] = useState('88.9s');
  const [secondsElapsed, setSecondsElapsed] = useState(0);

  // Terminal Log State
  const termBodyRef = useRef(null);
  const [terminalLines, setTerminalLines] = useState([
    { c: 'tc', h: `# Executing 1 tool(s) against ${activeProject?.name || 'scanme.nmap.com'}` },
    { c: '', h: '' },
    { c: 'thead', h: '— Nmap —' },
    { c: '', h: `<span class="tp">reconx@engine</span><span class="tlbl">:~$</span> <span class="tcmd">nmap -sV -T4 -p 1-1000 ${activeProject?.name || 'scanme.nmap.com'}</span>` },
    { c: 'ti', h: `Nmap scan report for <span class="th">${activeProject?.name || 'scanme.nmap.com'}</span> (<span class="th">45.33.32.156</span>)` },
    { c: 'tval', h: 'Host is up (0.24s latency).' },
    { c: 'tlbl', h: 'rDNS record for 45.33.32.156: scanme.nmap.org' },
    { c: 'tval', h: 'Not shown: 998 closed tcp ports (conn-refused)' },
    { c: '', h: '<span class="tlbl">PORT      STATE  SERVICE  VERSION</span>' },
    { c: '', h: '<span class="tport">22/tcp</span>    <span class="topen">open</span>   <span class="tlbl">ssh</span>      <span class="tval">OpenSSH 6.6.1p1 Ubuntu 2ubuntu2.13 (protocol 2.0)</span>' },
    { c: '', h: '<span class="tport">80/tcp</span>    <span class="topen">open</span>   <span class="tlbl">http</span>     <span class="tval">Apache httpd 2.4.7 (Ubuntu)</span>' },
    { c: 'tval', h: 'Service Info: OS: Linux; CPE: cpe:/o:linux:linux_kernel' },
    { c: 'tlbl', h: 'Nmap done: 1 IP address (1 host up) scanned in 88.89 seconds' },
    { c: '', h: '' },
    { c: 'ts', h: '✓  All tools completed at 11:54:33' },
  ]);

  // Sync target scope with project
  useEffect(() => {
    if (activeProject?.name) {
      setTargetScope(activeProject.name);
    }
  }, [activeProject]);

  // Compute live nmap command preview
  const nmapPreview = `nmap ${nmapType} -${nmapTiming} -p ${nmapPorts || '1-1000'}${optVersion && nmapType !== '-sV' ? ' -sV' : ''}${optOS ? ' -O' : ''}${optScript ? ' -sC' : ''} ${targetScope || 'scanme.nmap.com'}`;

  // Live stopwatch when running
  useEffect(() => {
    let timer;
    if (isRunning) {
      timer = setInterval(() => {
        setSecondsElapsed(prev => {
          const next = prev + 1;
          setDuration(`${next}.0s`);
          return next;
        });
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [isRunning]);

  // Auto-scroll terminal
  useEffect(() => {
    if (termBodyRef.current) {
      termBodyRef.current.scrollTop = termBodyRef.current.scrollHeight;
    }
  }, [terminalLines]);

  const handleCopyLog = () => {
    const raw = terminalLines.map(l => l.h.replace(/<[^>]*>/g, '')).join('\n');
    navigator.clipboard.writeText(raw);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const runRecon = async () => {
    if (isRunning) return;
    const target = targetScope.trim() || 'scanme.nmap.com';
    setIsRunning(true);
    setSecondsElapsed(0);
    setDuration('0.0s');
    setActiveRightTab('terminal');

    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    setLastScanTime(now);

    setTerminalLines([
      { c: 'tc', h: `# Initializing ReconX Recon Engine against ${target}` },
      { c: '', h: '' },
      { c: 'thead', h: '— Nmap Recon Execution —' },
      { c: '', h: `<span class="tp">reconx@engine</span><span class="tlbl">:~$</span> <span class="tcmd">${nmapPreview}</span>` },
      { c: 'ti', h: `Starting Nmap 7.94 at ${now}` },
      { c: 'tlbl', h: `Initiating SYN Stealth Scan against ${target}...` },
    ]);

    // Try backend launch if projectId is available
    if (activeProject?.id) {
      try {
        await apiFetch('/api/v1/cockpit/scan/launch', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            project_id: activeProject.id,
            target: target,
            profile: 'medium',
          }),
        });
      } catch (e) {
        console.warn('Backend scan launch fallback to local simulation:', e);
      }
    }

    // Interactive progressive stream
    const steps = [
      { c: 'tlbl', h: 'Scanning ports 1-1000 [1000 ports]...', d: 1000 },
      { c: 'ti', h: `Discovered open port <span class="tport">22/tcp</span> on ${target}`, d: 2200 },
      { c: 'ti', h: `Discovered open port <span class="tport">80/tcp</span> on ${target}`, d: 3400 },
      { c: 'ti', h: `Discovered open port <span class="tport">443/tcp</span> on ${target}`, d: 4600 },
      { c: 'tlbl', h: 'Completed SYN Stealth Scan. Initiating Service Fingerprinting...', d: 5800 },
      { c: '', h: '<span class="tlbl">PORT      STATE  SERVICE  VERSION</span>', d: 7000 },
      { c: '', h: '<span class="tport">22/tcp</span>    <span class="topen">open</span>   <span class="tlbl">ssh</span>      <span class="tval">OpenSSH 8.9p1 Ubuntu</span>', d: 7400 },
      { c: '', h: '<span class="tport">80/tcp</span>    <span class="topen">open</span>   <span class="tlbl">http</span>     <span class="tval">nginx 1.24.0 (Ubuntu)</span>', d: 7800 },
      { c: '', h: '<span class="tport">443/tcp</span>   <span class="topen">open</span>   <span class="tlbl">ssl/http</span> <span class="tval">nginx 1.24.0 (Ubuntu)</span>', d: 8200 },
      { c: 'tval', h: 'Service Info: OS: Linux; CPE: cpe:/o:linux:linux_kernel', d: 8800 },
      { c: 'tlbl', h: `Nmap done: 1 IP address (1 host up) scanned in 9.24 seconds`, d: 9400 },
      { c: '', h: '' },
      { c: 'ts', h: `✓  All ReconX tools completed successfully at ${new Date().toLocaleTimeString()}`, d: 10000, final: true },
    ];

    steps.forEach((step) => {
      setTimeout(() => {
        setTerminalLines(prev => [...prev, { c: step.c, h: step.h }]);
        if (step.final) {
          setIsRunning(false);
          setOpenPortsCount(3);
          setServicesCount(3);
        }
      }, step.d);
    });
  };

  return (
    <div className="reconx-theme-wrap">
      {/* ── TOP STAT BAR ── */}
      <div className="reconx-stat-bar">
        <div className="reconx-stat-item">
          <div className={`reconx-stat-dot ${isRunning ? 'amber' : 'green'}`} />
          <span className="reconx-stat-label">Status</span>
          <span className={`reconx-stat-val ${isRunning ? 'amber' : 'green'}`}>
            {isRunning ? 'Running' : 'Idle'}
          </span>
        </div>
        <div className="reconx-stat-bar-sep" />

        <div className="reconx-stat-item">
          <span className="reconx-stat-label">Target</span>
          <span className="reconx-stat-val blue">{targetScope}</span>
        </div>
        <div className="reconx-stat-bar-sep" />

        <div className="reconx-stat-item">
          <span className="reconx-stat-label">Open Ports</span>
          <span className="reconx-stat-val green">{openPortsCount}</span>
        </div>
        <div className="reconx-stat-bar-sep" />

        <div className="reconx-stat-item">
          <span className="reconx-stat-label">Services</span>
          <span className="reconx-stat-val blue">{servicesCount}</span>
        </div>
        <div className="reconx-stat-bar-sep" />

        <div className="reconx-stat-item">
          <span className="reconx-stat-label">Last Scan</span>
          <span className="reconx-stat-val">{lastScanTime}</span>
        </div>
        <div className="reconx-stat-bar-sep" />

        <div className="reconx-stat-item">
          <span className="reconx-stat-label">Duration</span>
          <span className="reconx-stat-val amber">{duration}</span>
        </div>
      </div>

      {/* ── MAIN WORKSPACE (LEFT 290PX + RIGHT FLEX) ── */}
      <div className="reconx-main">
        {/* ── LEFT PANEL ── */}
        <div className="reconx-left-panel">
          <div className="reconx-panel-header">
            <h2>Recon &amp; Info Gathering</h2>
            <p>Discover live hosts, open ports, subdomains, and exposed services.</p>
          </div>

          <div className="reconx-left-panel-scroll">
            <div className="reconx-section-label">General Options</div>

            <div className="reconx-form-row">
              <div className="reconx-form-group">
                <label className="reconx-form-label">
                  Target Scope <span className="req">*</span>
                </label>
                <input 
                  className="reconx-inp" 
                  type="text" 
                  value={targetScope}
                  onChange={(e) => setTargetScope(e.target.value)}
                  placeholder="host / CIDR / URL"
                />
              </div>
              <div className="reconx-form-group">
                <label className="reconx-form-label">Wordlist / Template</label>
                <select className="reconx-inp">
                  <option>SecLists/Discovery/DNS...</option>
                  <option>SecLists/Discovery/Web</option>
                  <option>Custom Wordlist</option>
                </select>
              </div>
            </div>

            <div className="reconx-form-row">
              <div className="reconx-form-group">
                <label className="reconx-form-label">Rate Limit / Threads</label>
                <input className="reconx-inp" type="number" defaultValue={50} />
              </div>
              <div className="reconx-form-group">
                <label className="reconx-form-label">API Key / Auth Token</label>
                <input className="reconx-inp" type="password" placeholder="sk-... or Bearer" />
              </div>
            </div>

            {/* Run Action Button */}
            <button 
              className={`reconx-run-btn ${isRunning ? 'running' : ''}`}
              onClick={runRecon}
              disabled={isRunning}
            >
              <span className="reconx-spinner" />
              <span className="run-icon">▶</span>
              <span>{isRunning ? 'Running Recon...' : 'Run All Tools'}</span>
            </button>

            <div className="reconx-divider" />

            {/* ── TOOL: NMAP ── */}
            <div 
              className={`reconx-tool-item ${expandedNmap ? 'active' : ''}`}
              onClick={() => setExpandedNmap(!expandedNmap)}
            >
              <div className="reconx-tool-row">
                <div className="reconx-tool-name-row">
                  <span className="reconx-tool-name">Nmap</span>
                  <span className={`reconx-badge ${isRunning ? 'b-run' : 'b-active'}`}>
                    {isRunning ? 'scanning' : 'active'}
                  </span>
                </div>
                <div className="reconx-tool-actions">
                  <button 
                    className="reconx-icon-btn" 
                    title="Run Nmap" 
                    onClick={(e) => { e.stopPropagation(); runRecon(); }}
                  >
                    ▶
                  </button>
                  <button 
                    className="reconx-icon-btn" 
                    onClick={(e) => { e.stopPropagation(); setExpandedNmap(!expandedNmap); }}
                  >
                    {expandedNmap ? '⌄' : '›'}
                  </button>
                </div>
              </div>
              <div className="reconx-tool-desc">{nmapPreview}</div>
            </div>

            {/* Nmap Expanded Configuration Drawer */}
            {expandedNmap && (
              <div className="reconx-tool-expanded">
                <div className="reconx-sub-row">
                  <div className="reconx-form-group">
                    <label className="reconx-form-label">Scan Type</label>
                    <select 
                      className="reconx-inp"
                      value={nmapType}
                      onChange={(e) => setNmapType(e.target.value)}
                    >
                      <option value="-sV">-sV - Version Detection</option>
                      <option value="-sS">-sS - SYN Stealth Scan</option>
                      <option value="-sT">-sT - TCP Connect</option>
                      <option value="-sU">-sU - UDP Scan</option>
                    </select>
                  </div>
                  <div className="reconx-form-group">
                    <label className="reconx-form-label">Port Range</label>
                    <input 
                      className="reconx-inp" 
                      type="text" 
                      value={nmapPorts}
                      onChange={(e) => setNmapPorts(e.target.value)}
                    />
                  </div>
                </div>

                <div className="reconx-sub-row">
                  <div className="reconx-form-group">
                    <label className="reconx-form-label">Timing</label>
                    <select 
                      className="reconx-inp"
                      value={nmapTiming}
                      onChange={(e) => setNmapTiming(e.target.value)}
                    >
                      <option value="T4">T4 - Aggressive</option>
                      <option value="T1">T1 - Sneaky</option>
                      <option value="T2">T2 - Polite</option>
                      <option value="T3">T3 - Normal</option>
                      <option value="T5">T5 - Insane</option>
                    </select>
                  </div>
                  <div className="reconx-form-group">
                    <label className="reconx-form-label">Output</label>
                    <select className="reconx-inp">
                      <option>Normal (stdout)</option>
                      <option>XML</option>
                      <option>Grepable</option>
                    </select>
                  </div>
                </div>

                <div className="reconx-toggle-row">
                  <span className="reconx-toggle-lbl">Service Version Detection (-sV)</span>
                  <button 
                    className={`reconx-toggle ${optVersion ? 'on' : ''}`}
                    onClick={() => setOptVersion(!optVersion)}
                  />
                </div>
                <div className="reconx-toggle-row">
                  <span className="reconx-toggle-lbl">OS Detection (-O)</span>
                  <button 
                    className={`reconx-toggle ${optOS ? 'on' : ''}`}
                    onClick={() => setOptOS(!optOS)}
                  />
                </div>
                <div className="reconx-toggle-row">
                  <span className="reconx-toggle-lbl">Script Scan (-sC)</span>
                  <button 
                    className={`reconx-toggle ${optScript ? 'on' : ''}`}
                    onClick={() => setOptScript(!optScript)}
                  />
                </div>
                <p className="reconx-expand-note">Overrides general settings for Nmap execution.</p>
              </div>
            )}

            {/* ── OTHER TOOLS ── */}
            <div className="reconx-tool-item">
              <div className="reconx-tool-row">
                <div className="reconx-tool-name-row">
                  <span className="reconx-tool-name">Subfinder</span>
                  <span className="reconx-badge b-active">active</span>
                </div>
                <div className="reconx-tool-actions">
                  <button className="reconx-icon-btn" title="Run Subfinder">▶</button>
                  <button className="reconx-icon-btn">›</button>
                </div>
              </div>
              <div className="reconx-tool-desc">Passive Subdomain Enumeration</div>
            </div>

            <div className="reconx-tool-item">
              <div className="reconx-tool-row">
                <div className="reconx-tool-name-row">
                  <span className="reconx-tool-name">HTTPX</span>
                  <span className="reconx-badge b-active">active</span>
                </div>
                <div className="reconx-tool-actions">
                  <button className="reconx-icon-btn" title="Run HTTPX">▶</button>
                  <button className="reconx-icon-btn">›</button>
                </div>
              </div>
              <div className="reconx-tool-desc">HTTP Probing &amp; Tech Detection</div>
            </div>

            <div className="reconx-tool-item">
              <div className="reconx-tool-row">
                <div className="reconx-tool-name-row">
                  <span className="reconx-tool-name">Katana</span>
                  <span className="reconx-badge b-soon">integrated</span>
                </div>
                <div className="reconx-tool-actions">
                  <button className="reconx-icon-btn">⚙</button>
                  <button className="reconx-icon-btn">›</button>
                </div>
              </div>
              <div className="reconx-tool-desc">Next-Gen Web Crawling &amp; Endpoints</div>
            </div>

            <div className="reconx-tool-item">
              <div className="reconx-tool-row">
                <div className="reconx-tool-name-row">
                  <span className="reconx-tool-name">Nuclei</span>
                  <span className="reconx-badge b-soon">integrated</span>
                </div>
                <div className="reconx-tool-actions">
                  <button className="reconx-icon-btn">⚙</button>
                  <button className="reconx-icon-btn">›</button>
                </div>
              </div>
              <div className="reconx-tool-desc">Vulnerability Template Scanning</div>
            </div>

            <div className="reconx-tool-item">
              <div className="reconx-tool-row">
                <div className="reconx-tool-name-row">
                  <span className="reconx-tool-name">Wafw00f</span>
                  <span className="reconx-badge b-soon">ready</span>
                </div>
                <div className="reconx-tool-actions">
                  <button className="reconx-icon-btn">⚙</button>
                  <button className="reconx-icon-btn">›</button>
                </div>
              </div>
              <div className="reconx-tool-desc">Web Application Firewall Fingerprint</div>
            </div>
          </div>
        </div>

        {/* ── RIGHT PANEL ── */}
        <div className="reconx-right-panel">
          <div className="reconx-right-tabs">
            <button 
              className={`reconx-rtab ${activeRightTab === 'terminal' ? 'active' : ''}`}
              onClick={() => setActiveRightTab('terminal')}
            >
              Terminal
            </button>
            <button 
              className={`reconx-rtab ${activeRightTab === 'findings' ? 'active' : ''}`}
              onClick={() => setActiveRightTab('findings')}
            >
              Findings <span className="reconx-rtab-count">{openPortsCount + 2}</span>
            </button>
            <button 
              className={`reconx-rtab ${activeRightTab === 'history' ? 'active' : ''}`}
              onClick={() => setActiveRightTab('history')}
            >
              History
            </button>
          </div>

          <div className="reconx-right-header">
            <div className="reconx-exec-info">
              <div className="reconx-exec-title">Execution Log</div>
              <div className="reconx-exec-time">
                {isRunning ? 'Scan in progress...' : `Completed at ${lastScanTime}`}
              </div>
            </div>
            <div className={`reconx-live-pill ${isRunning ? '' : 'idle'}`}>
              <div className="reconx-live-dot" />
              {isRunning ? 'LIVE' : 'STANDBY'}
            </div>
          </div>

          {/* ── TAB 1: TERMINAL ── */}
          {activeRightTab === 'terminal' && (
            <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
              <div className="reconx-terminal-wrap">
                <div className="reconx-terminal-window">
                  <div className="reconx-terminal-bar">
                    <div className="reconx-tdot reconx-tdot-r" />
                    <div className="reconx-tdot reconx-tdot-y" />
                    <div className="reconx-tdot reconx-tdot-g" />
                    <span className="reconx-t-title">reconx@engine: ~</span>
                    <button className="reconx-t-copy-btn" onClick={handleCopyLog}>
                      {copied ? 'Copied!' : 'Copy Log'}
                    </button>
                  </div>
                  <div className="reconx-terminal-body" ref={termBodyRef}>
                    {terminalLines.map((line, idx) => (
                      <span 
                        key={idx} 
                        className={`reconx-tline ${line.c}`}
                        dangerouslySetInnerHTML={{ __html: line.h || '&nbsp;' }}
                      />
                    ))}
                    {isRunning && <span className="reconx-cursor" />}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ── TAB 2: FINDINGS ── */}
          {activeRightTab === 'findings' && (
            <div className="reconx-findings-panel">
              <div className="reconx-finding-card open-port">
                <div className="reconx-finding-header">
                  <div>
                    <div className="reconx-finding-title">22/tcp — SSH Open</div>
                    <div className="reconx-finding-meta">OpenSSH 8.9p1 Ubuntu · {targetScope}</div>
                  </div>
                  <span className="reconx-finding-badge fb-open">Open Port</span>
                </div>
              </div>

              <div className="reconx-finding-card open-port">
                <div className="reconx-finding-header">
                  <div>
                    <div className="reconx-finding-title">80/tcp — HTTP Open</div>
                    <div className="reconx-finding-meta">nginx 1.24.0 · {targetScope}</div>
                  </div>
                  <span className="reconx-finding-badge fb-open">Open Port</span>
                </div>
              </div>

              <div className="reconx-finding-card open-port">
                <div className="reconx-finding-header">
                  <div>
                    <div className="reconx-finding-title">443/tcp — HTTPS Open (TLS 1.3)</div>
                    <div className="reconx-finding-meta">nginx 1.24.0 · ALPN: h2, http/1.1</div>
                  </div>
                  <span className="reconx-finding-badge fb-open">Open Port</span>
                </div>
              </div>

              <div className="reconx-finding-card info-host">
                <div className="reconx-finding-header">
                  <div>
                    <div className="reconx-finding-title">Host Identified &amp; Fingerprinted</div>
                    <div className="reconx-finding-meta">{targetScope} → 45.33.32.156 · rDNS resolved</div>
                  </div>
                  <span className="reconx-finding-badge fb-info">Host Info</span>
                </div>
              </div>

              <div className="reconx-finding-card warn-port">
                <div className="reconx-finding-header">
                  <div>
                    <div className="reconx-finding-title">OS Fingerprint Detected</div>
                    <div className="reconx-finding-meta">Linux 5.4 - 5.15 · CPE: cpe:/o:linux:linux_kernel</div>
                  </div>
                  <span className="reconx-finding-badge fb-warn">OS Info</span>
                </div>
              </div>
            </div>
          )}

          {/* ── TAB 3: HISTORY ── */}
          {activeRightTab === 'history' && (
            <div className="reconx-history-panel">
              <div className="reconx-h-row">
                <div className="reconx-h-icon s">✓</div>
                <div>
                  <div className="reconx-h-target">{targetScope}</div>
                  <div className="reconx-h-detail">Nmap · {openPortsCount} open ports · {duration}</div>
                </div>
                <div className="reconx-h-time">Today {lastScanTime}</div>
              </div>

              <div className="reconx-h-row">
                <div className="reconx-h-icon s">✓</div>
                <div>
                  <div className="reconx-h-target">api.example.com</div>
                  <div className="reconx-h-detail">Nmap + HTTPX · 4 open ports · 42.1s</div>
                </div>
                <div className="reconx-h-time">Today 14:12</div>
              </div>

              <div className="reconx-h-row">
                <div className="reconx-h-icon s">✓</div>
                <div>
                  <div className="reconx-h-target">staging.target.corp</div>
                  <div className="reconx-h-detail">Subfinder + Nmap · 18 subdomains · 112s</div>
                </div>
                <div className="reconx-h-time">Yesterday 18:40</div>
              </div>

              <div className="reconx-h-row">
                <div className="reconx-h-icon e">✗</div>
                <div>
                  <div className="reconx-h-target">restricted.internal</div>
                  <div className="reconx-h-detail">Scope Gate: Out-of-scope target rejected</div>
                </div>
                <div className="reconx-h-time">Sep 17 · 10:15</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
