/**
 * GraphQL Security & Schema Analysis Manager (Stage 45: GraphQL Voyager + GraphQL Cop).
 * Provides Nmap-style tabbed configuration, live WebSocket execution monitoring, KPI summary cards,
 * and interactive tables for GraphQL endpoints, schemas, types, queries, mutations, subscriptions, and security findings.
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

class GraphQLSecurityManager {
    constructor() {
        this.currentJobId = null;
        this.isPaused = false;
        this.activeSubTab = 'endpoints';
        this.activeConfigTab = 'general';
        this.socket = null;
        this.init();
    }

    
    inspectRecordById(id, title) {
        const record = this.recordsMap.get(String(id));
        if (record) this.inspectRecord(record, title);
    }

    deleteEndpointById(id) {
        const ep = this.recordsMap.get(String(id));
        if (ep) this.deleteEndpoint(ep.id);
    }

    init() {
        this.setupWebSocket();
        setTimeout(() => {
            if (document.getElementById('view-graphql') && document.getElementById('view-graphql').style.display !== 'none') {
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
                    console.error("[GraphQLSecurity] WS Parse Error:", e);
                }
            };
        } catch (e) {
            console.error("[GraphQLSecurity] WebSocket init failed:", e);
        }
    }

    handleLiveEvent(msg) {
        if (!msg) return;
        const eventType = msg.event || msg.type;
        if (msg.job_id && this.currentJobId && msg.job_id !== this.currentJobId) return;

        if (eventType === 'job_started' || eventType === 'progress') {
            const pct = msg.percent || msg.progress || 10;
            this.updateProgressBar(pct);
            if (msg.status_text || msg.message) {
                this.updateStatusText(msg.status_text || msg.message);
                this.logExecution(`[PROG] ${msg.status_text || msg.message}`);
            }
            document.getElementById('gqlBtnResume') && (document.getElementById('gqlBtnResume').style.display = 'none');
            document.getElementById('gqlBtnPause') && (document.getElementById('gqlBtnPause').style.display = 'inline-block');
        } else if (eventType === 'schema_discovered' || eventType === 'vulnerabilities_found' || eventType === 'completion_status' || eventType === 'job_completed') {
            const st = msg.status || 'Completed';
            this.updateStatusText(`Scan ${st}.`);
            this.updateProgressBar(st === 'Completed' ? 100 : 0);
            this.logExecution(`[DONE] Scan finished: ${st}. ${msg.error || ''}`);
            document.getElementById('gqlBtnPause') && (document.getElementById('gqlBtnPause').style.display = 'inline-block');
            document.getElementById('gqlBtnResume') && (document.getElementById('gqlBtnResume').style.display = 'none');
            this.currentJobId = null;
            this.loadDashboard();
        }
    }

    switchConfigTab(tabName) {
        this.activeConfigTab = tabName;
        document.querySelectorAll('.gql-cfg-tab').forEach(b => {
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
        document.querySelectorAll('.gql-cfg-panel').forEach(p => {
            p.style.display = (p.id === `gql-cfg-${tabName}`) ? 'block' : 'none';
        });
    }

    switchSubTab(tabName) {
        this.activeSubTab = tabName;
        document.querySelectorAll('.gql-nav-tab').forEach(b => {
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

        document.getElementById('gqlTableEndpoints') && (document.getElementById('gqlTableEndpoints').style.display = tabName === 'endpoints' ? 'table' : 'none');
        document.getElementById('gqlTableSchemas') && (document.getElementById('gqlTableSchemas').style.display = tabName === 'schemas' ? 'table' : 'none');
        document.getElementById('gqlTableTypes') && (document.getElementById('gqlTableTypes').style.display = tabName === 'types' ? 'table' : 'none');
        document.getElementById('gqlTableQueries') && (document.getElementById('gqlTableQueries').style.display = tabName === 'queries' ? 'table' : 'none');
        document.getElementById('gqlTableSubscriptions') && (document.getElementById('gqlTableSubscriptions').style.display = tabName === 'subscriptions' ? 'table' : 'none');
        document.getElementById('gqlTableFindings') && (document.getElementById('gqlTableFindings').style.display = tabName === 'findings' ? 'table' : 'none');

        this.loadDashboard();
    }

    updateProgressBar(pct) {
        const bar = document.getElementById('gqlProgressBar');
        if (bar) {
            bar.style.width = `${pct}%`;
            bar.innerText = `${pct}%`;
        }
    }

    updateStatusText(text) {
        const el = document.getElementById('gqlStatusText');
        if (el) el.innerText = text;
    }

    logExecution(text) {
        const logBox = document.getElementById('gqlExecutionLog');
        if (logBox) {
            const timeStr = new Date().toLocaleTimeString();
            logBox.innerText += `\n[${timeStr}] ${text}`;
            logBox.scrollTop = logBox.scrollHeight;
        }
    }

    async loadDashboard() {
        await Promise.all([
            this.loadEndpoints(),
            this.loadSchemas(),
            this.loadTypesAndFields(),
            this.loadQueriesAndMutations(),
            this.loadSubscriptions(),
            this.loadFindings()
        ]);
    }

    async loadEndpoints() {
        const tbody = document.getElementById('gqlTbodyEndpoints');
        if (!tbody) return;
        try {
            const res = await fetch('/api/v1/graphql/endpoints?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            document.getElementById('kpiGqlEndpoints') && (document.getElementById('kpiGqlEndpoints').innerText = res.meta?.total_items || items.length);

            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No GraphQL endpoints discovered yet. Launch GraphQL Voyager or Cop to begin introspection and security auditing.</td></tr>';
                return;
            }

            items.forEach(ep => this.recordsMap.set(String(ep.id), ep));
            tbody.innerHTML = items.map(ep => {
                const badge = ep.risk_score >= 80 ? `<span style="color:#fff; background:#dc2626; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:bold;">HIGH (${ep.risk_score})</span>` :
                              ep.risk_score >= 50 ? `<span style="color:#fff; background:#ea580c; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:bold;">MEDIUM (${ep.risk_score})</span>` :
                              `<span style="color:#fff; background:#10b981; padding:2px 6px; border-radius:4px; font-size:11px; font-weight:bold;">LOW (${ep.risk_score})</span>`;
                const aiDesc = ep.ai_summary ? (ep.ai_summary.summary_text || ep.ai_summary.priority || 'Analyzed') : 'Introspection ready';
                return `
                    <tr style="border-bottom:1px solid var(--border); background:var(--bg);">
                        <td style="padding:10px; font-weight:bold; color:var(--blue);">${ep.source_tool || 'voyager'}</td>
                        <td style="padding:10px; font-family:monospace; word-break:break-all;"><a href="${safeUrl(ep.endpoint_url)}" target="_blank" rel="noopener noreferrer" style="color:#3b82f6;">${escapeHtml(ep.endpoint_url)}</a></td>
                        <td style="padding:10px;">${ep.introspection_enabled ? '<span style="color:#ea580c;">Enabled</span>' : '<span style="color:#10b981;">Protected</span>'}</td>
                        <td style="padding:10px;">${badge}</td>
                        <td style="padding:10px; font-size:12px; color:var(--muted); max-width:280px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${aiDesc}</td>
                        <td style="padding:10px; text-align:right;">
                            <button onclick="window.graphqlSecurityManager.inspectRecordById('${escapeHtml(String(ep.id))}', 'Endpoint Summary')"  style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect</button>
                            <button onclick="window.graphqlSecurityManager.deleteEndpointById('${escapeHtml(String(ep.id))}')" style="padding:4px 8px; background:#dc2626; border:none; border-radius:4px; color:#fff; cursor:pointer; font-size:11px; margin-left:4px;">Delete</button>
                        </td>
                    </tr>
                `;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading GraphQL endpoints.</td></tr>';
        }
    }

    async loadSchemas() {
        const tbody = document.getElementById('gqlTbodySchemas');
        if (!tbody) return;
        try {
            const res = await fetch('/api/v1/graphql/schemas?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            document.getElementById('kpiGqlSchemas') && (document.getElementById('kpiGqlSchemas').innerText = res.meta?.total_items || items.length);

            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No GraphQL schemas extracted yet. Run GraphQL Voyager to extract SDL node tree.</td></tr>';
                return;
            }

            items.forEach((s, idx) => { s._id = s.id || ('s_' + idx); this.recordsMap.set(String(s._id), s); });
            tbody.innerHTML = items.map(s => `
                <tr style="border-bottom:1px solid var(--border); background:var(--bg);">
                    <td style="padding:10px; font-family:monospace;">${escapeHtml(s.endpoint_url)}</td>
                    <td style="padding:10px; color:#3b82f6; font-weight:bold;">${s.types_count || 0}</td>
                    <td style="padding:10px; color:#10b981; font-weight:bold;">${s.queries_count || 0} / ${s.mutations_count || 0}</td>
                    <td style="padding:10px;">${s.subscriptions_count || 0}</td>
                    <td style="padding:10px;"><span style="background:var(--bg3); padding:2px 6px; border-radius:4px;">Score: ${s.complexity_score || 1}</span></td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.graphqlSecurityManager.inspectRecordById('${escapeHtml(String(s._id))}', 'GraphQL SDL Tree & Schema Architecture')"  style="padding:4px 8px; background:#3b82f6; border:none; border-radius:4px; color:#fff; cursor:pointer; font-size:11px; font-weight:bold;">🌐 View Node Tree</button>
                    </td>
                </tr>
            `).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading schemas.</td></tr>';
        }
    }

    async loadTypesAndFields() {
        const tbody = document.getElementById('gqlTbodyTypes');
        if (!tbody) return;
        try {
            const res = await fetch('/api/v1/graphql/types').then(r => r.json());
            const items = res.types || [];
            document.getElementById('kpiGqlTypes') && (document.getElementById('kpiGqlTypes').innerText = items.length);

            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">No GraphQL types discovered.</td></tr>';
                return;
            }

            tbody.innerHTML = items.map(t => `
                <tr style="border-bottom:1px solid var(--border); background:var(--bg);">
                    <td style="padding:10px; font-family:monospace; font-weight:bold; color:#a855f7;">${escapeHtml(t.type_name)}</td>
                    <td style="padding:10px;">${t.type_kind}</td>
                    <td style="padding:10px; color:var(--muted);">${t.description || '—'}</td>
                    <td style="padding:10px;"><span style="background:var(--bg3); padding:2px 6px; border-radius:4px;">${(t.fields_list||[]).length} fields</span></td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.graphqlSecurityManager.inspectRecordById('${escapeHtml(String(t._id))}', 'Type Definition: ' + escapeHtml(t.type_name || ''))"  style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Fields</button>
                    </td>
                </tr>
            `).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:#dc2626;">Error loading types.</td></tr>';
        }
    }

    async loadQueriesAndMutations() {
        const tbody = document.getElementById('gqlTbodyQueries');
        if (!tbody) return;
        try {
            const [qRes, mRes] = await Promise.all([
                fetch('/api/v1/graphql/queries').then(r => r.json()),
                fetch('/api/v1/graphql/mutations').then(r => r.json())
            ]);
            const queries = (qRes.queries || []).map(q => ({ ...q, op_type: 'Query' }));
            const mutations = (mRes.mutations || []).map(m => ({ ...m, op_type: 'Mutation' }));
            const items = [...queries, ...mutations];
            document.getElementById('kpiGqlQueries') && (document.getElementById('kpiGqlQueries').innerText = items.length);

            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No queries or mutations discovered.</td></tr>';
                return;
            }

            items.forEach((o, idx) => { o._id = o.id || ('o_' + idx); this.recordsMap.set(String(o._id), o); });
            tbody.innerHTML = items.map(o => {
                const color = o.op_type === 'Mutation' ? '#e11d48' : '#3b82f6';
                const adminBadge = o.is_admin_function ? `<span style="background:#dc2626; color:#fff; padding:2px 6px; border-radius:4px; font-size:10px; margin-left:6px;">ADMIN</span>` : '';
                return `
                    <tr style="border-bottom:1px solid var(--border); background:var(--bg);">
                        <td style="padding:10px; font-weight:bold; color:${color};">${o.op_type}</td>
                        <td style="padding:10px; font-family:monospace; font-weight:bold;">${o.query_name || o.mutation_name}${adminBadge}</td>
                        <td style="padding:10px; font-family:monospace; color:#10b981;">${o.return_type || '—'}</td>
                        <td style="padding:10px;">${(o.arguments_list||[]).map(a => `${a.name || a}: ${a.type || ''}`).join(', ') || 'None'}</td>
                        <td style="padding:10px; color:var(--muted);">${o.description || '—'}</td>
                        <td style="padding:10px; text-align:right;">
                            <button onclick='window.graphqlSecurityManager.inspectRecord(${JSON.stringify(o).replace(/'/g, "&#39;")}, "${o.op_type}: ${o.query_name || o.mutation_name}")' style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect</button>
                        </td>
                    </tr>
                `;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading queries/mutations.</td></tr>';
        }
    }

    async loadSubscriptions() {
        const tbody = document.getElementById('gqlTbodySubscriptions');
        if (!tbody) return;
        try {
            const res = await fetch('/api/v1/graphql/subscriptions').then(r => r.json());
            const items = res.subscriptions || [];

            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">No subscriptions discovered.</td></tr>';
                return;
            }

            items.forEach((s, idx) => { s._id = s.id || ('s_' + idx); this.recordsMap.set(String(s._id), s); });
            tbody.innerHTML = items.map(s => `
                <tr style="border-bottom:1px solid var(--border); background:var(--bg);">
                    <td style="padding:10px; font-family:monospace; font-weight:bold; color:#14b8a6;">${s.subscription_name}</td>
                    <td style="padding:10px; font-family:monospace; color:#10b981;">${s.return_type}</td>
                    <td style="padding:10px;">${(s.arguments_list||[]).map(a => `${a.name || a}: ${a.type || ''}`).join(', ') || 'None'}</td>
                    <td style="padding:10px; color:var(--muted);">${s.description || '—'}</td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick='window.graphqlSecurityManager.inspectRecord(${JSON.stringify(s).replace(/'/g, "&#39;")}, "Subscription: ${s.subscription_name}")' style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect</button>
                    </td>
                </tr>
            `).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:#dc2626;">Error loading subscriptions.</td></tr>';
        }
    }

    async loadFindings() {
        const tbody = document.getElementById('gqlTbodyFindings');
        if (!tbody) return;
        try {
            const res = await fetch('/api/v1/graphql/findings').then(r => r.json());
            const items = res.findings || [];
            document.getElementById('kpiGqlFindings') && (document.getElementById('kpiGqlFindings').innerText = items.length);

            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No GraphQL security vulnerabilities found. Run a GraphQL Cop security audit to check alias overloading, batch abuse, and broken authentication.</td></tr>';
                return;
            }

            items.forEach((f, idx) => { f._id = f.id || ('f_' + idx); this.recordsMap.set(String(f._id), f); });
            tbody.innerHTML = items.map(f => {
                const badge = f.severity.toLowerCase() === 'critical' ? `<span style="background:#991b1b; color:#fff; padding:2px 6px; border-radius:4px; font-weight:bold;">CRITICAL</span>` :
                              f.severity.toLowerCase() === 'high' ? `<span style="background:#dc2626; color:#fff; padding:2px 6px; border-radius:4px; font-weight:bold;">HIGH</span>` :
                              f.severity.toLowerCase() === 'medium' ? `<span style="background:#ea580c; color:#fff; padding:2px 6px; border-radius:4px; font-weight:bold;">MEDIUM</span>` :
                              `<span style="background:#3b82f6; color:#fff; padding:2px 6px; border-radius:4px; font-weight:bold;">LOW</span>`;
                return `
                    <tr style="border-bottom:1px solid var(--border); background:var(--bg);">
                        <td style="padding:10px;">${badge}</td>
                        <td style="padding:10px; font-weight:bold; color:var(--text);">${escapeHtml(f.title)}</td>
                        <td style="padding:10px; font-family:monospace; color:#3b82f6;">${f.endpoint_url}</td>
                        <td style="padding:10px; color:var(--muted); max-width:320px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${f.description}</td>
                        <td style="padding:10px; font-weight:bold;">${f.cvss_score || '—'}</td>
                        <td style="padding:10px; text-align:right;">
                            <button onclick="window.graphqlSecurityManager.inspectRecordById('${escapeHtml(String(f._id))}', 'Vulnerability: ' + escapeHtml(f.title || ''))"  style="padding:4px 8px; background:#dc2626; border:none; border-radius:4px; color:#fff; cursor:pointer; font-size:11px; font-weight:bold;">Evidence</button>
                        </td>
                    </tr>
                `;
            }).join('');
        } catch (e) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading security findings.</td></tr>';
        }
    }

    async startScan() {
        const tool = document.getElementById('gqlScanTool') ? document.getElementById('gqlScanTool').value : 'graphql_voyager';
        const target = document.getElementById('gqlScanTarget') ? document.getElementById('gqlScanTarget').value : 'http://jaiz.vercel.app/graphql';
        const threads = document.getElementById('gqlCfgThreads') ? parseInt(document.getElementById('gqlCfgThreads').value) : 10;
        const timeout = document.getElementById('gqlCfgTimeout') ? parseInt(document.getElementById('gqlCfgTimeout').value) : 60;
        const maxDepth = document.getElementById('gqlCfgMaxDepth') ? parseInt(document.getElementById('gqlCfgMaxDepth').value) : 10;
        const authType = document.getElementById('gqlCfgAuthType') ? document.getElementById('gqlCfgAuthType').value : 'none';
        const authToken = document.getElementById('gqlCfgAuthToken') ? document.getElementById('gqlCfgAuthToken').value : '';

        const payload = {
            tool: tool,
            target: target,
            threads: threads,
            timeout: timeout,
            max_query_depth: maxDepth,
            auth_type: authType,
            auth_token: authToken,
            introspection: true,
            export_schema: true,
            analyze_ai: true
        };

        try {
            this.updateStatusText(`Launching ${tool} scan against ${target}...`);
            this.updateProgressBar(5);
            this.logExecution(`[INIT] POST /api/v1/graphql/start -> Tool: ${tool}, Target: ${target}`);

            const res = await fetch('/api/v1/graphql/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }).then(r => r.json());

            if (res.job_id) {
                this.currentJobId = res.job_id;
                this.logExecution(`[SUCCESS] Job launched with ID: ${res.job_id}`);
                this.updateStatusText(`Job ${res.job_id} running...`);
                document.getElementById('gqlBtnPause') && (document.getElementById('gqlBtnPause').style.display = 'inline-block');
                document.getElementById('gqlBtnResume') && (document.getElementById('gqlBtnResume').style.display = 'none');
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
            const res = await fetch(`/api/v1/graphql/${this.currentJobId}/pause`, { method: 'POST' }).then(r => r.json());
            if (res.status === 'paused') {
                this.isPaused = true;
                this.updateStatusText(`Job ${this.currentJobId} paused.`);
                this.logExecution(`[PAUSE] Scan paused.`);
                document.getElementById('gqlBtnPause') && (document.getElementById('gqlBtnPause').style.display = 'none');
                document.getElementById('gqlBtnResume') && (document.getElementById('gqlBtnResume').style.display = 'inline-block');
            }
        } catch (e) {
            console.error("[GraphQLSecurity] Pause error:", e);
        }
    }

    async resumeScan() {
        if (!this.currentJobId) return;
        try {
            const res = await fetch(`/api/v1/graphql/${this.currentJobId}/resume`, { method: 'POST' }).then(r => r.json());
            if (res.status === 'resumed') {
                this.isPaused = false;
                this.updateStatusText(`Job ${this.currentJobId} resumed.`);
                this.logExecution(`[RESUME] Scan resumed.`);
                document.getElementById('gqlBtnResume') && (document.getElementById('gqlBtnResume').style.display = 'none');
                document.getElementById('gqlBtnPause') && (document.getElementById('gqlBtnPause').style.display = 'inline-block');
            }
        } catch (e) {
            console.error("[GraphQLSecurity] Resume error:", e);
        }
    }

    async cancelScan() {
        if (!this.currentJobId) return;
        try {
            await fetch(`/api/v1/graphql/${this.currentJobId}/stop`, { method: 'POST' });
            this.updateStatusText('Job cancelled.');
            this.updateProgressBar(0);
            this.logExecution(`[CANCEL] Scan stopped.`);
            this.currentJobId = null;
        } catch (e) {
            console.error("[GraphQLSecurity] Cancel error:", e);
        }
    }

    async retryScan() {
        if (this.currentJobId) await this.cancelScan();
        this.startScan();
    }

    async ingestUpstreamRoutes() {
        try {
            this.updateStatusText("Checking discovered API routes for GraphQL candidates...");
            const res = await fetch('/api/v1/graphql/ingest-upstream', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ project_id: 'default' })
            }).then(r => r.json());

            this.logExecution(`[INGEST] Found ${res.candidates_found || 0} GraphQL candidates from upstream discovery.`);
            if (res.candidates_found > 0) {
                this.updateStatusText(`Ingested ${res.candidates_found} GraphQL candidates.`);
            } else {
                this.updateStatusText(`No new GraphQL candidates found in upstream API routes.`);
            }
            this.loadEndpoints();
        } catch (e) {
            console.error("[GraphQLSecurity] Ingest error:", e);
        }
    }

    async deleteEndpoint(endpointId) {
        if (!confirm("Are you sure you want to delete this GraphQL endpoint and all its associated schemas and findings?")) return;
        try {
            await fetch(`/api/v1/graphql/${endpointId}`, { method: 'DELETE' });
            this.loadDashboard();
        } catch (e) {
            console.error("[GraphQLSecurity] Delete error:", e);
        }
    }

    inspectRecord(record, title) {
        document.getElementById('gqlModalTitle') && (document.getElementById('gqlModalTitle').innerText = title);
        const modal = document.getElementById('gqlPreviewModal');
        const summaryDiv = document.getElementById('gqlModalSummary');
        const codeArea = document.getElementById('gqlModalCode');

        if (summaryDiv) {
            if (record.sdl_content) {
                summaryDiv.innerHTML = `<b>Endpoint:</b> ${record.endpoint_url}<br><b>Types:</b> ${record.types_count || 0} | <b>Queries:</b> ${record.queries_count || 0} | <b>Mutations:</b> ${record.mutations_count || 0}<br><b>Complexity Score:</b> ${record.complexity_score || 1}`;
            } else if (record.severity) {
                summaryDiv.innerHTML = `<b>Severity:</b> <span style="color:#e11d48; font-weight:bold;">${record.severity.toUpperCase()}</span><br><b>CVSS:</b> ${record.cvss_score || 'N/A'}<br><b>Recommendation:</b> ${record.recommendation || 'No specific action provided.'}`;
            } else {
                summaryDiv.innerHTML = `<b>Record Details:</b> ${record.description || record.endpoint_url || title}`;
            }
        }

        if (codeArea) {
            if (record.sdl_content) {
                codeArea.value = record.sdl_content;
            } else {
                codeArea.value = JSON.stringify(record, null, 2);
            }
        }

        if (modal) modal.style.display = 'flex';
    }
}

window.graphqlSecurityManager = new GraphQLSecurityManager();
