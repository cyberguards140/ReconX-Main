/**
 * Advanced JavaScript Analysis Manager (Stage 43: jsluice + Waymore).
 * Provides Nmap-style tabbed configuration, live execution monitoring, KPI summary cards,
 * and interactive gallery tables for AST code intelligence, historical archives, endpoints, and secrets.
 */


function safeUrl(url) {
    if (!url || typeof url !== 'string') return '#';
    const trimmed = url.trim();
    if (/^(https?:\/\/|\/|#)/i.test(trimmed)) {
        return escapeHtml(trimmed);
    }
    return '#';
}

function openSafeUrl(url) {
    const s = safeUrl(url);
    if (s !== '#') window.open(s, '_blank', 'noopener,noreferrer');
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

class JSAnalysisManager {
    constructor() {
        this.currentJobId = null;
        this.isPaused = false;
        this.activeSubTab = 'intelligence';
        this.activeConfigTab = 'general';
        this.socket = null;
        this.init();
    }

    
    previewItemById(id) {
        const item = this.recordsMap.get(String(id));
        if (item) this.previewItem(item.item_type, item.code_snippet, item.line_number, item.risk_score);
    }

    openUrlById(id) {
        const u = this.recordsMap.get(String(id));
        if (u && u.url) openSafeUrl(u.url);
    }

    init() {
        this.setupWebSocket();
        // Load data on init or when switched
        setTimeout(() => {
            if (document.getElementById('view-jsanalysis') && document.getElementById('view-jsanalysis').style.display !== 'none') {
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
                    console.error("[JSAnalysis] WS Parse Error:", e);
                }
            };
        } catch (e) {
            console.error("[JSAnalysis] WebSocket init failed:", e);
        }
    }

    handleLiveEvent(msg) {
        if (!msg) return;
        const eventType = msg.event || msg.type;
        if (msg.job_id && this.currentJobId && msg.job_id !== this.currentJobId) return;

        if (eventType === 'job_started') {
            this.updateStatusText(`Running scan (${msg.tool || 'jsanalysis'})...`);
            this.updateProgressBar(10);
            this.logExecution(`[INFO] Started ${msg.tool} job on target ${msg.target || ''}`);
            document.getElementById('jsaBtnResume') && (document.getElementById('jsaBtnResume').style.display = 'none');
            document.getElementById('jsaBtnPause') && (document.getElementById('jsaBtnPause').style.display = 'inline-block');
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
            document.getElementById('jsaBtnPause') && (document.getElementById('jsaBtnPause').style.display = 'inline-block');
            document.getElementById('jsaBtnResume') && (document.getElementById('jsaBtnResume').style.display = 'none');
            this.currentJobId = null;
            this.loadDashboard();
        }
    }

    switchConfigTab(tabName) {
        this.activeConfigTab = tabName;
        document.querySelectorAll('.jsa-cfg-tab').forEach(b => {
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
        document.querySelectorAll('.jsa-cfg-panel').forEach(p => {
            p.style.display = (p.id === `jsa-cfg-${tabName}`) ? 'block' : 'none';
        });
    }

    switchSubTab(tabName) {
        this.activeSubTab = tabName;
        document.querySelectorAll('.jsa-nav-tab').forEach(b => {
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

        document.getElementById('jsaTableIntelligence').style.display = (tabName === 'intelligence') ? 'table' : 'none';
        document.getElementById('jsaTableHistory').style.display = (tabName === 'history') ? 'table' : 'none';
        document.getElementById('jsaTableFiles').style.display = (tabName === 'files') ? 'table' : 'none';
        document.getElementById('jsaTableEndpoints').style.display = (tabName === 'endpoints') ? 'table' : 'none';
        document.getElementById('jsaTableSecrets').style.display = (tabName === 'secrets') ? 'table' : 'none';

        if (tabName === 'intelligence') this.loadIntelligence();
        else if (tabName === 'history') this.loadHistory();
        else if (tabName === 'files') this.loadFiles();
        else if (tabName === 'endpoints') this.loadEndpoints();
        else if (tabName === 'secrets') this.loadSecrets();
    }

    async loadDashboard() {
        await Promise.all([
            this.loadIntelligence(),
            this.loadHistory(),
            this.loadFiles(),
            this.loadEndpoints(),
            this.loadSecrets()
        ]);
        this.updateKPIs();
    }

    async updateKPIs() {
        try {
            const [intelRes, histRes, filesRes, secsRes, epRes] = await Promise.all([
                fetch('/api/v1/jsanalysis/intelligence?page=1&size=100').then(r => r.json()),
                fetch('/api/v1/jsanalysis/history?page=1&size=100').then(r => r.json()),
                fetch('/api/v1/jsanalysis/files?page=1&size=100').then(r => r.json()),
                fetch('/api/v1/jsanalysis/secrets?page=1&size=100').then(r => r.json()),
                fetch('/api/v1/jsanalysis/endpoints?page=1&size=100').then(r => r.json())
            ]);

            const intelData = intelRes.data || [];
            const histData = histRes.data || [];
            const filesData = filesRes.data || [];
            const secsData = secsRes.data || [];
            const epData = epRes.data || [];

            const highRiskCount = intelData.filter(i => (i.risk_score || 0) > 70 || i.severity === 'High' || i.severity === 'Critical').length;

            document.getElementById('kpiJsaIntel') && (document.getElementById('kpiJsaIntel').innerText = intelRes.meta?.total || intelData.length);
            document.getElementById('kpiJsaHistory') && (document.getElementById('kpiJsaHistory').innerText = histRes.meta?.total || histData.length);
            document.getElementById('kpiJsaFiles') && (document.getElementById('kpiJsaFiles').innerText = filesRes.meta?.total || filesData.length);
            document.getElementById('kpiJsaHighRisk') && (document.getElementById('kpiJsaHighRisk').innerText = highRiskCount);
            document.getElementById('kpiJsaSecrets') && (document.getElementById('kpiJsaSecrets').innerText = secsRes.meta?.total || secsData.length);
        } catch (e) {
            console.error("[JSAnalysis] KPI update error:", e);
        }
    }

    async loadIntelligence() {
        const tbody = document.getElementById('jsaTbodyIntelligence');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">Loading AST code intelligence...</td></tr>';
        try {
            const res = await fetch('/api/v1/jsanalysis/intelligence?page=1&size=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No AST code intelligence items discovered yet. Launch a jsluice scan to extract AST logic.</td></tr>';
                return;
            }
            items.forEach((i, idx) => { i._id = i.id || ('i_' + idx); this.recordsMap.set(String(i._id), i); });
            tbody.innerHTML = items.map(i => {
                const sevColor = (i.severity === 'Critical' || i.severity === 'High') ? '#dc2626' : ((i.severity === 'Medium') ? '#ea580c' : '#3b82f6');
                return `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:${sevColor}; color:#fff; padding:3px 8px; border-radius:4px; font-size:11px; font-weight:bold;">${i.severity || 'Medium'}</span></td>
                    <td style="padding:10px; font-weight:bold; color:var(--blue);">${i.item_type || 'Info'}</td>
                    <td style="padding:10px;"><code style="background:var(--bg); padding:4px 8px; border-radius:4px; color:#10b981; font-family:monospace; display:block; max-width:450px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${(i.code_snippet || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;">Line ${i.line_number || 1}</td>
                    <td style="padding:10px;"><span style="font-weight:bold; color:${(i.risk_score > 70) ? '#dc2626' : '#ea580c'};">${i.risk_score || 0}/100</span></td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.jsAnalysisManager.previewItemById('${escapeHtml(String(i._id))}')" style="background:var(--bg3); border:1px solid var(--border); padding:4px 8px; border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect AST</button>
                    </td>
                </tr>`;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading AST code intelligence.</td></tr>';
        }
    }

    async loadHistory() {
        const tbody = document.getElementById('jsaTbodyHistory');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">Loading Waymore historical URLs...</td></tr>';
        try {
            const res = await fetch('/api/v1/jsanalysis/history?page=1&size=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">No historical URLs found. Launch a Waymore scan to archive endpoints.</td></tr>';
                return;
            }
            items.forEach((u, idx) => { u._id = u.id || ('u_' + idx); this.recordsMap.set(String(u._id), u); });
            tbody.innerHTML = items.map(u => `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:var(--bg3); padding:3px 8px; border-radius:4px; font-weight:bold; font-size:12px;">${u.source_provider || 'Waymore'}</span></td>
                    <td style="padding:10px;"><code style="color:var(--blue);">${(u.url || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;"><span style="background:${(u.status_code === 200) ? '#059669' : '#d97706'}; color:#fff; padding:2px 6px; border-radius:3px; font-size:11px;">${u.status_code || 200}</span></td>
                    <td style="padding:10px;">${u.has_javascript ? '✔ YES' : 'NO'}</td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.jsAnalysisManager.openUrlById('${escapeHtml(String(u._id))}')" " style="background:transparent; border:1px solid var(--border); padding:4px 8px; border-radius:4px; color:var(--muted); cursor:pointer; font-size:11px;">Open URL ↗</button>
                    </td>
                </tr>`).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:#dc2626;">Error loading historical URLs.</td></tr>';
        }
    }

    async loadFiles() {
        const tbody = document.getElementById('jsaTbodyFiles');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">Loading discovered JS files...</td></tr>';
        try {
            const res = await fetch('/api/v1/jsanalysis/files?page=1&size=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">No JavaScript files recorded.</td></tr>';
                return;
            }
            tbody.innerHTML = items.map(f => `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><code>${(f.url || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;">${f.size ? (Math.round(f.size / 1024) + ' KB') : 'N/A'}</td>
                    <td style="padding:10px;">${(f.technologies || []).join(', ') || 'Vanilla JS'}</td>
                    <td style="padding:10px;"><span style="font-weight:bold; color:${(f.risk_score > 70) ? '#dc2626' : '#059669'};">${f.risk_score || 0}/100</span></td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.jsAnalysisManager.viewFileDetails('${f.id}')" style="background:var(--blue); border:none; padding:4px 10px; border-radius:4px; color:#fff; cursor:pointer; font-size:11px;">Inspect AST</button>
                    </td>
                </tr>`).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:#dc2626;">Error loading files.</td></tr>';
        }
    }

    async loadEndpoints() {
        const tbody = document.getElementById('jsaTbodyEndpoints');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px; color:var(--muted);">Loading endpoints...</td></tr>';
        try {
            const res = await fetch('/api/v1/jsanalysis/endpoints?page=1&size=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px; color:var(--muted);">No API endpoints discovered yet.</td></tr>';
                return;
            }
            tbody.innerHTML = items.map(ep => `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:var(--blue); color:#fff; padding:2px 6px; border-radius:3px; font-size:11px; font-weight:bold;">${ep.method || 'GET'}</span></td>
                    <td style="padding:10px;"><code style="color:var(--text);">${(ep.url || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;">${ep.endpoint_type || 'REST API'}</td>
                    <td style="padding:10px;">${ep.timestamp ? ep.timestamp.split('T')[0] : 'Today'}</td>
                </tr>`).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px; color:#dc2626;">Error loading endpoints.</td></tr>';
        }
    }

    async loadSecrets() {
        const tbody = document.getElementById('jsaTbodySecrets');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px; color:var(--muted);">Loading secrets...</td></tr>';
        try {
            const res = await fetch('/api/v1/jsanalysis/secrets?page=1&size=50').then(r => r.json());
            const items = res.data || [];
            if (!items.length) {
                tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px; color:var(--muted);">No secrets extracted.</td></tr>';
                return;
            }
            items.forEach((s, idx) => { s._id = s.id || ('s_' + idx); this.recordsMap.set(String(s._id), s); });
            tbody.innerHTML = items.map(s => {
                const sevColor = (s.severity === 'Critical' || s.severity === 'High') ? '#dc2626' : '#ea580c';
                return `
                <tr style="border-bottom:1px solid var(--border);">
                    <td style="padding:10px;"><span style="background:${sevColor}; color:#fff; padding:3px 8px; border-radius:4px; font-size:11px; font-weight:bold;">${s.severity || 'Medium'}</span></td>
                    <td style="padding:10px; font-weight:bold;">${s.secret_type || 'Key'}</td>
                    <td style="padding:10px;"><code style="background:var(--bg); padding:4px 8px; border-radius:4px; color:#dc2626; font-family:monospace;">${(s.value || '').replace(/</g, '&lt;')}</code></td>
                    <td style="padding:10px;"><span style="font-weight:bold; color:#dc2626;">${s.risk_score || 85}/100</span></td>
                </tr>`;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:20px; color:#dc2626;">Error loading secrets.</td></tr>';
        }
    }

    async startScan() {
        const tool = document.getElementById('jsaScanTool') ? document.getElementById('jsaScanTool').value : 'jsluice';
        const target = document.getElementById('jsaScanTarget') ? document.getElementById('jsaScanTarget').value : 'http://jaiz.vercel.app';
        const mode = document.getElementById('jsaCfgMode') ? document.getElementById('jsaCfgMode').value : 'urls';
        const threads = document.getElementById('jsaCfgThreads') ? parseInt(document.getElementById('jsaCfgThreads').value) : 10;
        const timeout = document.getElementById('jsaCfgTimeout') ? parseInt(document.getElementById('jsaCfgTimeout').value) : 120;

        const payload = {
            tool: tool,
            target: target,
            mode: mode,
            threads: threads,
            timeout: timeout,
            extract_secrets: true,
            extract_endpoints: true,
            extract_code_intelligence: true,
            wayback_machine: true,
            common_crawl: true,
            alienvault_otx: true,
            urlscan: true,
            virustotal: true,
            download_javascript: true
        };

        try {
            this.updateStatusText(`Launching ${tool} scan against ${target}...`);
            this.updateProgressBar(5);
            this.logExecution(`[INIT] POST /api/v1/jsanalysis/start -> Tool: ${tool}, Target: ${target}`);

            const res = await fetch('/api/v1/jsanalysis/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(r => r.json());

            if (res.job_id) {
                this.currentJobId = res.job_id;
                this.logExecution(`[SUCCESS] Job launched with ID: ${res.job_id}`);
                this.updateStatusText(`Job ${res.job_id} running...`);
                document.getElementById('jsaBtnPause') && (document.getElementById('jsaBtnPause').style.display = 'inline-block');
                document.getElementById('jsaBtnResume') && (document.getElementById('jsaBtnResume').style.display = 'none');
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
            const res = await fetch(`/api/v1/jsanalysis/${this.currentJobId}/pause`, { method: 'POST' }).then(r => r.json());
            if (res.status === 'paused') {
                this.isPaused = true;
                this.updateStatusText(`Job ${this.currentJobId} paused.`);
                this.logExecution(`[PAUSE] Scan paused.`);
                document.getElementById('jsaBtnPause') && (document.getElementById('jsaBtnPause').style.display = 'none');
                document.getElementById('jsaBtnResume') && (document.getElementById('jsaBtnResume').style.display = 'inline-block');
            }
        } catch (e) {
            console.error("[JSAnalysis] Pause error:", e);
        }
    }

    async resumeScan() {
        if (!this.currentJobId) return;
        try {
            const res = await fetch(`/api/v1/jsanalysis/${this.currentJobId}/resume`, { method: 'POST' }).then(r => r.json());
            if (res.status === 'resumed') {
                this.isPaused = false;
                this.updateStatusText(`Job ${this.currentJobId} resumed.`);
                this.logExecution(`[RESUME] Scan resumed.`);
                document.getElementById('jsaBtnResume') && (document.getElementById('jsaBtnResume').style.display = 'none');
                document.getElementById('jsaBtnPause') && (document.getElementById('jsaBtnPause').style.display = 'inline-block');
            }
        } catch (e) {
            console.error("[JSAnalysis] Resume error:", e);
        }
    }

    async cancelScan() {
        if (!this.currentJobId) return;
        try {
            await fetch(`/api/v1/jsanalysis/${this.currentJobId}/stop`, { method: 'POST' });
            this.updateStatusText(`Job ${this.currentJobId} cancelled.`);
            this.updateProgressBar(0);
            this.logExecution(`[CANCEL] Job terminated.`);
            this.currentJobId = null;
            document.getElementById('jsaBtnPause') && (document.getElementById('jsaBtnPause').style.display = 'inline-block');
            document.getElementById('jsaBtnResume') && (document.getElementById('jsaBtnResume').style.display = 'none');
        } catch (e) {
            console.error("[JSAnalysis] Cancel error:", e);
        }
    }

    retryScan() {
        if (this.currentJobId) this.cancelScan();
        setTimeout(() => this.startScan(), 500);
    }

    updateProgressBar(pct) {
        const bar = document.getElementById('jsaProgressBar');
        if (bar) bar.style.width = `${pct}%`;
    }

    updateStatusText(text) {
        const el = document.getElementById('jsaStatusText');
        if (el) el.innerText = text;
    }

    logExecution(msg) {
        const log = document.getElementById('jsaExecLog');
        if (!log) return;
        const time = new Date().toLocaleTimeString();
        log.innerHTML += `<div><span style="color:var(--muted);">[${time}]</span> ${msg}</div>`;
        log.scrollTop = log.scrollHeight;
    }

    previewItem(title, snippet, line, risk) {
        const modal = document.getElementById('jsaPreviewModal');
        if (!modal) return;
        document.getElementById('jsaModalTitle').innerText = `AST Code Intelligence: ${title}`;
        document.getElementById('jsaModalRiskScore').innerHTML = `<span style="font-weight:bold; color:${(risk > 70) ? '#dc2626' : '#ea580c'};">Risk Score: ${risk}/100</span> (Discovered at line ${line})`;
        document.getElementById('jsaModalSummary').innerText = `AST analysis detected client-side ${title} logic. Review for authorization checks, token validation, or debugging artifacts.`;
        document.getElementById('jsaModalCode').value = snippet;
        modal.style.display = 'flex';
    }

    async viewFileDetails(fileId) {
        try {
            const details = await fetch(`/api/v1/jsanalysis/${fileId}`).then(r => r.json());
            const modal = document.getElementById('jsaPreviewModal');
            if (!modal) return;
            document.getElementById('jsaModalTitle').innerText = `AST Details: ${details.url}`;
            document.getElementById('jsaModalRiskScore').innerHTML = `<span style="font-weight:bold; color:${(details.risk_score > 70) ? '#dc2626' : '#059669'};">Risk Score: ${details.risk_score || 0}/100</span>`;
            document.getElementById('jsaModalSummary').innerText = `File Size: ${details.size ? Math.round(details.size/1024)+' KB' : 'N/A'} | Endpoints: ${(details.endpoints||[]).length} | Secrets: ${(details.secrets||[]).length} | AST Items: ${(details.code_intelligence||[]).length}`;
            
            let codeDump = `// File: ${details.url}\n// Technologies: ${(details.technologies||[]).join(', ')}\n\n`;
            if (details.code_intelligence && details.code_intelligence.length) {
                codeDump += `// --- AST CODE INTELLIGENCE ---\n`;
                details.code_intelligence.forEach(ci => {
                    codeDump += `// [Line ${ci.line}] [${ci.severity}] ${ci.type}: ${ci.snippet}\n`;
                });
                codeDump += `\n`;
            }
            if (details.endpoints && details.endpoints.length) {
                codeDump += `// --- EXTRACTED ENDPOINTS ---\n`;
                details.endpoints.forEach(ep => {
                    codeDump += `// [${ep.method}] ${ep.url} (${ep.type})\n`;
                });
                codeDump += `\n`;
            }
            if (details.secrets && details.secrets.length) {
                codeDump += `// --- HARDCODED SECRETS ---\n`;
                details.secrets.forEach(sc => {
                    codeDump += `// [${sc.severity}] ${sc.type}: ${sc.value}\n`;
                });
            }
            document.getElementById('jsaModalCode').value = codeDump;
            modal.style.display = 'flex';
        } catch (e) {
            console.error("[JSAnalysis] Details error:", e);
        }
    }
}

window.jsAnalysisManager = new JSAnalysisManager();
