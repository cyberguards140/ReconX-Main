/**
 * Advanced API Discovery Manager (Stage 44: Arjun + Kiterunner).
 * Provides Nmap-style tabbed configuration, live execution monitoring, KPI summary cards,
 * and interactive tables for API endpoints, routes, hidden parameters, and specifications.
 */


function safeUrl(url) {
    if (!url || typeof url !== 'string') return '#';
    const trimmed = url.trim();
    if (/^(https?:\/\/|\/|#)/i.test(trimmed)) {
        return escapeHtml(trimmed);
    }
    return '#';
}

function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

class APIDiscoveryManager {
    constructor() {
        this.currentJobId = null;
        this.isPaused = false;
        this.activeSubTab = 'endpoints';
        this.activeConfigTab = 'general';
        this.socket = null;
        this.recordsMap = new Map();
        this.init();
    }

    inspectRecordById(id, title) {
        const record = this.recordsMap.get(String(id));
        if (record) this.previewEndpoint(record.id || id);
    }

    init() {
        this.setupWebSocket();
        setTimeout(() => {
            if (document.getElementById('view-apidiscovery') && document.getElementById('view-apidiscovery').style.display !== 'none') {
                this.loadDashboard();
            }
        }, 500);
    }

    setupWebSocket() {
        if (window.brokerSocket) return;
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const token = localStorage.getItem('reconx_token') || '';
        const wsUrl = `${protocol}//${window.location.host}/api/v1/ws/live?token=${encodeURIComponent(token)}`;
        try {
            this.socket = new WebSocket(wsUrl);
            this.socket.onmessage = (event) => {
                try {
                    const msg = JSON.parse(event.data);
                    this.handleLiveEvent(msg);
                } catch (e) {
                    console.error("[APIDiscovery] WS Parse Error:", e);
                }
            };
        } catch (e) {
            console.error("[APIDiscovery] WebSocket init failed:", e);
        }
    }

    handleLiveEvent(msg) {
        if (!msg) return;
        const eventType = msg.event || msg.type;
        if (msg.job_id && this.currentJobId && msg.job_id !== this.currentJobId) return;

        if (eventType === 'job_started') {
            this.updateStatusText(`Running scan (${msg.tool || 'apidiscovery'})...`);
            this.updateProgressBar(10);
            this.logExecution(`[INFO] Started ${msg.tool} job on target ${msg.target || ''}`);
            document.getElementById('apiBtnResume') && (document.getElementById('apiBtnResume').style.display = 'none');
            document.getElementById('apiBtnPause') && (document.getElementById('apiBtnPause').style.display = 'inline-block');
        } else if (eventType === 'job_progress' || eventType === 'progress') {
            const pct = msg.percent || msg.progress || 50;
            this.updateProgressBar(pct);
            if (msg.status_text) this.updateStatusText(msg.status_text);
            if (msg.message) this.logExecution(`[PROG] ${msg.message}`);
        } else if (eventType === 'job_completed' || eventType === 'completion_status') {
            const st = msg.status || 'Completed';
            this.updateStatusText(`Scan ${st}.`);
            this.updateProgressBar(st === 'Completed' ? 100 : 0);
            this.logExecution(`[DONE] Scan finished: ${st}. ${msg.error || ''}`);
            document.getElementById('apiBtnPause') && (document.getElementById('apiBtnPause').style.display = 'inline-block');
            document.getElementById('apiBtnResume') && (document.getElementById('apiBtnResume').style.display = 'none');
            this.currentJobId = null;
            this.loadDashboard();
        }
    }

    switchConfigTab(tabName) {
        this.activeConfigTab = tabName;
        document.querySelectorAll('.api-cfg-tab').forEach(b => {
            if (b.getAttribute('data-cfg') === tabName) {
                b.classList.add('active');
                b.style.background = 'var(--bg3)';
                b.style.color = 'var(--text)';
                b.style.fontWeight = '600';
            } else {
                b.classList.remove('active');
                b.style.background = 'transparent';
                b.style.color = 'var(--muted)';
                b.style.fontWeight = 'normal';
            }
        });
        document.querySelectorAll('.api-cfg-panel').forEach(p => {
            p.style.display = (p.id === `api-cfg-${tabName}`) ? 'block' : 'none';
        });
    }

    switchSubTab(tabName) {
        this.activeSubTab = tabName;
        document.querySelectorAll('.api-nav-tab').forEach(b => {
            if (b.getAttribute('data-tab') === tabName) {
                b.classList.add('active');
                b.style.background = 'var(--bg3)';
                b.style.color = 'var(--text)';
                b.style.fontWeight = '600';
            } else {
                b.classList.remove('active');
                b.style.background = 'transparent';
                b.style.color = 'var(--muted)';
                b.style.fontWeight = 'normal';
            }
        });

        document.getElementById('apiTableEndpoints').style.display = (tabName === 'endpoints') ? 'table' : 'none';
        document.getElementById('apiTableRoutes').style.display = (tabName === 'routes') ? 'table' : 'none';
        document.getElementById('apiTableParameters').style.display = (tabName === 'parameters') ? 'table' : 'none';
        document.getElementById('apiTableSpecs').style.display = (tabName === 'specifications') ? 'table' : 'none';

        if (tabName === 'endpoints') this.loadEndpoints();
        else if (tabName === 'routes') this.loadRoutes();
        else if (tabName === 'parameters') this.loadParameters();
        else if (tabName === 'specifications') this.loadSpecifications();
    }

    async loadDashboard() {
        await Promise.all([
            this.loadEndpoints(),
            this.loadRoutes(),
            this.loadParameters(),
            this.loadSpecifications()
        ]);
        this.updateKPIs();
    }

    async updateKPIs() {
        try {
            const [epRes, rtRes, pmRes, spRes] = await Promise.all([
                fetch('/api/v1/apis/endpoints?page=1&limit=100').then(r => r.json()),
                fetch('/api/v1/apis/routes?page=1&limit=100').then(r => r.json()),
                fetch('/api/v1/apis/parameters?page=1&limit=100').then(r => r.json()),
                fetch('/api/v1/apis/specifications?page=1&limit=100').then(r => r.json())
            ]);

            const epData = epRes.data || [];
            const rtData = rtRes.data || [];
            const pmData = pmRes.data || [];
            const spData = spRes.data || [];

            const highRiskCount = epData.filter(i => (i.risk_score || 0) >= 75).length;

            document.getElementById('kpiApiEndpoints') && (document.getElementById('kpiApiEndpoints').innerText = epRes.meta?.total || epData.length);
            document.getElementById('kpiApiRoutes') && (document.getElementById('kpiApiRoutes').innerText = rtRes.meta?.total || rtData.length);
            document.getElementById('kpiApiParams') && (document.getElementById('kpiApiParams').innerText = pmRes.meta?.total || pmData.length);
            document.getElementById('kpiApiHighRisk') && (document.getElementById('kpiApiHighRisk').innerText = highRiskCount);
            document.getElementById('kpiApiSpecs') && (document.getElementById('kpiApiSpecs').innerText = spRes.meta?.total || spData.length);
        } catch (e) {
            console.error("[APIDiscovery] KPI update error:", e);
        }
    }

    async loadEndpoints() {
        const tbody = document.getElementById('apiTbodyEndpoints');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">Loading API endpoints...</td></tr>';
        try {
            const res = await fetch('/api/v1/apis/endpoints?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No API endpoints discovered yet. Launch an Arjun or Kiterunner scan to enumerate API surface.</td></tr>';
                return;
            }
            tbody.innerHTML = items.map(i => {
                const methColor = (i.method === 'POST' || i.method === 'PUT' || i.method === 'DELETE') ? '#ea580c' : '#3b82f6';
                const summaryText = i.ai_summary?.summary_text || (typeof i.ai_summary === 'string' ? i.ai_summary : 'API Route');
                const riskColor = (i.risk_score >= 80) ? '#dc2626' : ((i.risk_score >= 50) ? '#ea580c' : '#059669');
                return `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:${methColor}; color:#fff; padding:3px 8px; border-radius:4px; font-size:11px; font-weight:bold;">${i.method || 'GET'}</span></td>
                    <td style="padding:10px;"><code style="background:var(--bg); padding:4px 8px; border-radius:4px; color:var(--blue); font-family:monospace;">${(i.url || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;">${(i.parameters || []).length} params</td>
                    <td style="padding:10px;"><span style="font-weight:bold; color:${riskColor};">${i.risk_score || 0}/100</span></td>
                    <td style="padding:10px; color:var(--muted); font-size:12px;">${escapeHtml(summaryText)}</td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.apiDiscoveryManager.previewEndpoint('${i.id}')" style="background:var(--bg3); border:1px solid var(--border); padding:4px 8px; border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect</button>
                    </td>
                </tr>`;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading API endpoints.</td></tr>';
        }
    }

    async loadRoutes() {
        const tbody = document.getElementById('apiTbodyRoutes');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">Loading Kiterunner API routes...</td></tr>';
        try {
            const res = await fetch('/api/v1/apis/routes?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No API routes found. Launch a Kiterunner scan to discover routes.</td></tr>';
                return;
            }
            tbody.innerHTML = items.map(i => {
                const methColor = (i.method === 'POST' || i.method === 'PUT' || i.method === 'DELETE') ? '#ea580c' : '#3b82f6';
                const statusColor = (i.status_code >= 400) ? '#dc2626' : ((i.status_code >= 300) ? '#eab308' : '#10b981');
                return `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:${methColor}; color:#fff; padding:3px 8px; border-radius:4px; font-size:11px; font-weight:bold;">${i.method || 'GET'}</span></td>
                    <td style="padding:10px;"><code style="background:var(--bg); padding:4px 8px; border-radius:4px; color:var(--text); font-family:monospace;">${(i.route_path || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;"><span style="color:${statusColor}; font-weight:bold;">${i.status_code || 200}</span></td>
                    <td style="padding:10px;">${i.response_size || 0} B</td>
                    <td style="padding:10px;">${i.source_tool || 'kiterunner'}</td>
                    <td style="padding:10px;">${i.timestamp ? i.timestamp.split('T')[0] : 'Today'}</td>
                </tr>`;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading Kiterunner routes.</td></tr>';
        }
    }

    async loadParameters() {
        const tbody = document.getElementById('apiTbodyParameters');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">Loading discovered hidden parameters...</td></tr>';
        try {
            const res = await fetch('/api/v1/apis/parameters?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No parameters discovered yet. Launch an Arjun parameter discovery scan.</td></tr>';
                return;
            }
            tbody.innerHTML = items.map(p => `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><code style="background:var(--bg); padding:4px 8px; border-radius:4px; color:#10b981; font-weight:bold; font-family:monospace;">${(p.param_name || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;"><span style="background:var(--bg3); padding:2px 6px; border-radius:3px; font-size:11px;">${p.param_type || 'GET'}</span></td>
                    <td style="padding:10px;"><code style="color:var(--text);">${(p.url || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;">${p.is_hidden ? 'Yes' : 'No'}</td>
                    <td style="padding:10px;">${p.source_tool || 'arjun'}</td>
                    <td style="padding:10px;">${p.timestamp ? p.timestamp.split('T')[0] : 'Today'}</td>
                </tr>`).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading parameters.</td></tr>';
        }
    }

    async loadSpecifications() {
        const tbody = document.getElementById('apiTbodySpecs');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">Loading API specifications...</td></tr>';
        try {
            const res = await fetch('/api/v1/apis/specifications?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">No API specifications found.</td></tr>';
                return;
            }
            tbody.innerHTML = items.map(s => `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:var(--bg3); padding:3px 8px; border-radius:4px; font-weight:bold; color:var(--blue);">${s.spec_type || 'OpenAPI'}</span></td>
                    <td style="padding:10px;"><code style="color:var(--text);">${(s.url || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;">${s.endpoints_count || 1} routes</td>
                    <td style="padding:10px;">${s.source_tool || 'kiterunner'}</td>
                    <td style="padding:10px;">${s.timestamp ? s.timestamp.split('T')[0] : 'Today'}</td>
                </tr>`).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:#dc2626;">Error loading specifications.</td></tr>';
        }
    }

    async startScan() {
        const tool = document.getElementById('apiScanTool') ? document.getElementById('apiScanTool').value : 'arjun';
        const target = document.getElementById('apiScanTarget') ? document.getElementById('apiScanTarget').value : 'http://jaiz.vercel.app';
        const method = document.getElementById('apiCfgMethod') ? document.getElementById('apiCfgMethod').value : 'GET';
        const threads = document.getElementById('apiCfgThreads') ? parseInt(document.getElementById('apiCfgThreads').value) : 10;
        const timeout = document.getElementById('apiCfgTimeout') ? parseInt(document.getElementById('apiCfgTimeout').value) : 120;
        const scanMode = document.getElementById('apiCfgMode') ? document.getElementById('apiCfgMode').value : 'scan';
        const wordlist = document.getElementById('apiCfgWordlist') ? document.getElementById('apiCfgWordlist').value : '/usr/share/wordlists/routes-large.kite';

        const payload = {
            tool: tool,
            target: target,
            method: method,
            threads: threads,
            timeout: timeout,
            scan_mode: scanMode,
            wordlist: wordlist,
            include_hidden: true,
            extract_parameters: true,
            extract_specifications: true,
            analyze_ai: true
        };

        try {
            this.updateStatusText(`Launching ${tool} scan against ${target}...`);
            this.updateProgressBar(5);
            this.logExecution(`[INIT] POST /api/v1/apis/start -> Tool: ${tool}, Target: ${target}`);

            const res = await fetch('/api/v1/apis/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(r => r.json());

            if (res.job_id) {
                this.currentJobId = res.job_id;
                this.logExecution(`[SUCCESS] Job launched with ID: ${res.job_id}`);
                this.updateStatusText(`Job ${res.job_id} running...`);
                document.getElementById('apiBtnPause') && (document.getElementById('apiBtnPause').style.display = 'inline-block');
                document.getElementById('apiBtnResume') && (document.getElementById('apiBtnResume').style.display = 'none');
            } else {
                this.logExecution(`[ERROR] Scan start failed: ${JSON.stringify(res)}`);
                this.updateStatusText('Failed to launch scan.');
            }
        } catch (e) {
            this.logExecution(`[EXCEPTION] ${e.message}`);
            this.updateStatusText('Error starting scan.');
        }
    }

    async pauseScan() {
        if (!this.currentJobId) return;
        try {
            const res = await fetch(`/api/v1/apis/pause/${this.currentJobId}`, { method: 'POST' }).then(r => r.json());
            if (res.status === 'paused') {
                this.isPaused = true;
                this.updateStatusText(`Job ${this.currentJobId} paused.`);
                this.logExecution(`[PAUSE] Scan paused.`);
                document.getElementById('apiBtnPause') && (document.getElementById('apiBtnPause').style.display = 'none');
                document.getElementById('apiBtnResume') && (document.getElementById('apiBtnResume').style.display = 'inline-block');
            }
        } catch (e) {
            console.error("[APIDiscovery] Pause error:", e);
        }
    }

    async resumeScan() {
        if (!this.currentJobId) return;
        try {
            const res = await fetch(`/api/v1/apis/resume/${this.currentJobId}`, { method: 'POST' }).then(r => r.json());
            if (res.status === 'resumed') {
                this.isPaused = false;
                this.updateStatusText(`Job ${this.currentJobId} resumed.`);
                this.logExecution(`[RESUME] Scan resumed.`);
                document.getElementById('apiBtnResume') && (document.getElementById('apiBtnResume').style.display = 'none');
                document.getElementById('apiBtnPause') && (document.getElementById('apiBtnPause').style.display = 'inline-block');
            }
        } catch (e) {
            console.error("[APIDiscovery] Resume error:", e);
        }
    }

    async cancelScan() {
        if (!this.currentJobId) return;
        try {
            await fetch(`/api/v1/apis/stop/${this.currentJobId}`, { method: 'POST' });
            this.updateStatusText(`Job ${this.currentJobId} cancelled.`);
            this.updateProgressBar(0);
            this.logExecution(`[CANCEL] Job terminated.`);
            this.currentJobId = null;
            document.getElementById('apiBtnPause') && (document.getElementById('apiBtnPause').style.display = 'inline-block');
            document.getElementById('apiBtnResume') && (document.getElementById('apiBtnResume').style.display = 'none');
        } catch (e) {
            console.error("[APIDiscovery] Cancel error:", e);
        }
    }

    retryScan() {
        if (this.currentJobId) this.cancelScan();
        setTimeout(() => this.startScan(), 500);
    }

    updateProgressBar(pct) {
        const bar = document.getElementById('apiProgressBar');
        if (bar) bar.style.width = `${pct}%`;
    }

    updateStatusText(text) {
        const el = document.getElementById('apiStatusText');
        if (el) el.innerText = text;
    }

    logExecution(msg) {
        const log = document.getElementById('apiExecLog');
        if (!log) return;
        const time = new Date().toLocaleTimeString();
        log.innerHTML += `<div><span style="color:var(--muted);">[${time}]</span> ${msg}</div>`;
        log.scrollTop = log.scrollHeight;
    }

    async previewEndpoint(endpointId) {
        try {
            const details = await fetch(`/api/v1/apis/${endpointId}`).then(r => r.json());
            const modal = document.getElementById('apiPreviewModal');
            if (!modal) return;
            document.getElementById('apiModalTitle').innerText = `API Endpoint: ${details.method} ${details.url}`;
            document.getElementById('apiModalRiskScore').innerHTML = `<span style="font-weight:bold; color:${(details.risk_score >= 80) ? '#dc2626' : '#059669'};">Risk Score: ${details.risk_score || 0}/100</span>`;
            document.getElementById('apiModalSummary').innerText = `Status Code: ${details.status_code || 200} | Discovered Parameters: ${(details.discovered_parameters||[]).length} | Tool: ${details.source_tool || 'arjun'}`;

            let dump = `// Endpoint: ${details.method} ${details.url}\n`;
            dump += `// Risk Score: ${details.risk_score || 0}/100\n`;
            if (details.ai_summary) {
                dump += `// AI Evaluation: ${JSON.stringify(details.ai_summary, null, 2)}\n\n`;
            }
            if (details.discovered_parameters && details.discovered_parameters.length) {
                dump += `// --- DISCOVERED PARAMETERS ---\n`;
                details.discovered_parameters.forEach(p => {
                    dump += `// [${p.param_type}] ${p.param_name} (Hidden: ${p.is_hidden})\n`;
                });
            }
            document.getElementById('apiModalCode').value = dump;
            modal.style.display = 'flex';
        } catch (e) {
            console.error("[APIDiscovery] Details error:", e);
        }
    }
}

window.apiDiscoveryManager = new APIDiscoveryManager();
