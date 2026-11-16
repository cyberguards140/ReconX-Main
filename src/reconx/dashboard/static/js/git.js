/**
 * Git Exposure & Repository Recovery Manager (Stage 46: GitTools + git-dumper).
 * Provides Nmap-style tabbed GUI configuration, live WebSocket execution monitoring, KPI summary cards,
 * interactive directory tree browsers, commit log inspection, and hardcoded secret extraction tables.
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

class GitRecoveryManager {
    constructor() {
        this.currentJobId = null;
        this.isPaused = false;
        this.activeSubTab = 'repositories';
        this.activeConfigTab = 'general';
        this.socket = null;
        this.selectedRepoId = null;
        this.recordsMap = new Map();
        this.init();
    }

    
    inspectRecordById(id, title) {
        const record = this.recordsMap.get(String(id));
        if (record) this.inspectRecord(record, title);
    }

    exploreRepositoryById(id) {
        const repo = this.recordsMap.get(String(id));
        if (repo) this.exploreRepository(repo.id, repo.repository_url);
    }

    downloadZipById(id) {
        const repo = this.recordsMap.get(String(id));
        if (repo) this.downloadZip(repo.id);
    }

    deleteRepositoryById(id) {
        const repo = this.recordsMap.get(String(id));
        if (repo) this.deleteRepository(repo.id);
    }

    init() {
        this.setupWebSocket();
        setTimeout(() => {
            if (document.getElementById('view-git') && document.getElementById('view-git').style.display !== 'none') {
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
                    console.error("[GitRecovery] WS Parse Error:", e);
                }
            };
        } catch (e) {
            console.error("[GitRecovery] WebSocket init failed:", e);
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
            document.getElementById('gitBtnResume') && (document.getElementById('gitBtnResume').style.display = 'none');
            document.getElementById('gitBtnPause') && (document.getElementById('gitBtnPause').style.display = 'inline-block');
        } else if (eventType === 'log') {
            if (msg.message) {
                this.logExecution(`[LOG] ${msg.message}`);
            }
        } else if (eventType === 'git_recovered' || eventType === 'completion_status' || eventType === 'job_completed') {
            const st = msg.status || 'Completed';
            this.updateStatusText(`Recovery ${st}.`);
            this.updateProgressBar(st === 'Completed' ? 100 : 0);
            this.logExecution(`[DONE] Recovery finished: ${st}. ${msg.error || ''}`);
            document.getElementById('gitBtnPause') && (document.getElementById('gitBtnPause').style.display = 'inline-block');
            document.getElementById('gitBtnResume') && (document.getElementById('gitBtnResume').style.display = 'none');
            this.currentJobId = null;
            this.loadDashboard();
        }
    }

    switchConfigTab(tabName) {
        this.activeConfigTab = tabName;
        document.querySelectorAll('.git-cfg-tab').forEach(b => {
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
        document.querySelectorAll('.git-cfg-panel').forEach(p => {
            p.style.display = (p.id === `git-cfg-${tabName}`) ? 'block' : 'none';
        });
    }

    switchSubTab(tabName) {
        this.activeSubTab = tabName;
        document.querySelectorAll('.git-nav-tab').forEach(b => {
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
        document.querySelectorAll('.git-subpanel').forEach(p => {
            p.style.display = (p.id === `git-tab-${tabName}`) ? 'block' : 'none';
        });
        this.loadSubTabData();
    }

    async loadDashboard() {
        this.loadSubTabData();
        this.updateKPIs();
    }

    async updateKPIs() {
        try {
            const reposRes = await fetch('/api/v1/git/repositories?page=1&limit=100').then(r => r.json());
            const filesRes = await fetch('/api/v1/git/files?page=1&limit=1').then(r => r.json());
            const commitsRes = await fetch('/api/v1/git/commits?page=1&limit=1').then(r => r.json());
            const secretsRes = await fetch('/api/v1/git/secrets?page=1&limit=100').then(r => r.json());

            const totalRepos = reposRes.meta ? reposRes.meta.total : (reposRes.data ? reposRes.data.length : 0);
            const totalFiles = filesRes.meta ? filesRes.meta.total : 0;
            const totalCommits = commitsRes.meta ? commitsRes.meta.total : 0;
            const totalSecrets = secretsRes.meta ? secretsRes.meta.total : (secretsRes.data ? secretsRes.data.length : 0);
            let criticalSecrets = 0;
            if (secretsRes.data) {
                secretsRes.data.forEach(s => {
                    if (s.severity && s.severity.toLowerCase() === 'critical') criticalSecrets++;
                });
            }

            if (document.getElementById('gitKpiRepos')) document.getElementById('gitKpiRepos').textContent = totalRepos;
            if (document.getElementById('gitKpiFiles')) document.getElementById('gitKpiFiles').textContent = totalFiles;
            if (document.getElementById('gitKpiCommits')) document.getElementById('gitKpiCommits').textContent = totalCommits;
            if (document.getElementById('gitKpiSecrets')) document.getElementById('gitKpiSecrets').textContent = totalSecrets;
            if (document.getElementById('gitKpiCritical')) document.getElementById('gitKpiCritical').textContent = criticalSecrets;
        } catch (e) {
            console.error("[GitRecovery] KPI Load Error:", e);
        }
    }

    async loadSubTabData() {
        if (this.activeSubTab === 'repositories') await this.loadRepositories();
        else if (this.activeSubTab === 'files') await this.loadFiles();
        else if (this.activeSubTab === 'commits') await this.loadCommits();
        else if (this.activeSubTab === 'secrets') await this.loadSecrets();
        else if (this.activeSubTab === 'tree') await this.loadTree();
    }

    async loadRepositories() {
        const tbody = document.getElementById('gitTableRepositories');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--muted);">Loading recovered Git repositories...</td></tr>';

        try {
            const res = await fetch('/api/v1/git/repositories?page=1&limit=50').then(r => r.json());
            const items = res.data || [];
            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:20px; color:var(--muted);">No Git repositories recovered yet. Launch git-dumper or GitTools to discover and dump exposed .git folders.</td></tr>';
                return;
            }

            items.forEach(repo => this.recordsMap.set(String(repo.id), repo));
            tbody.innerHTML = items.map(repo => {
                const badge = repo.is_recovered
                    ? `<span style="padding:3px 8px; background:rgba(34,197,94,0.15); color:#22c55e; border-radius:12px; font-size:11px; font-weight:bold;">RECOVERED</span>`
                    : `<span style="padding:3px 8px; background:rgba(234,179,8,0.15); color:#eab308; border-radius:12px; font-size:11px;">DETECTED</span>`;

                const techBadges = (repo.technologies || []).map(t => `<span style="padding:2px 6px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; font-size:10px; margin-right:4px;">${t}</span>`).join('');
                const sizeMb = (repo.repository_size_bytes / (1024 * 1024)).toFixed(2);

                return `
                    <tr style="border-bottom:1px solid var(--border); font-size:12px;">
                        <td style="padding:10px; font-weight:bold; color:var(--text);">${escapeHtml(repo.repository_url)}</td>
                        <td style="padding:10px;">${badge}</td>
                        <td style="padding:10px;">${techBadges || '<span style="color:var(--muted);">Web / Generic</span>'}</td>
                        <td style="padding:10px; text-align:center;">
                            <span style="font-weight:600;">${repo.files_count}</span> files / <span style="font-weight:600;">${repo.commits_count}</span> commits
                        </td>
                        <td style="padding:10px; text-align:center;">
                            ${repo.secrets_count > 0 ? `<span style="color:#dc2626; font-weight:bold;">🔥 ${repo.secrets_count} Secrets</span>` : `<span style="color:var(--muted);">0</span>`}
                        </td>
                        <td style="padding:10px; text-align:center;">${sizeMb} MB</td>
                        <td style="padding:10px; text-align:right;">
                            <button onclick="window.gitRecoveryManager.exploreRepositoryById('${escapeHtml(String(repo.id))}')" style="padding:4px 8px; background:#3b82f6; border:none; border-radius:4px; color:#fff; cursor:pointer; font-size:11px; font-weight:bold; margin-right:4px;">📁 Tree View</button>
                            <button onclick="window.gitRecoveryManager.downloadZipById('${escapeHtml(String(repo.id))}')" style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px; margin-right:4px;">📦 ZIP</button>
                            <button onclick="window.gitRecoveryManager.inspectRecordById('${escapeHtml(String(repo.id))}', 'Repository Summary')"  style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect</button>
                            <button onclick="window.gitRecoveryManager.deleteRepositoryById('${escapeHtml(String(repo.id))}')" style="padding:4px 8px; background:#dc2626; border:none; border-radius:4px; color:#fff; cursor:pointer; font-size:11px; margin-left:4px;">Delete</button>
                        </td>
                    </tr>
                `;
            }).join('');
        } catch (e) {
            console.error("[GitRecovery] Repo load error:", e);
            tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding:20px; color:#dc2626;">Error loading repositories.</td></tr>';
        }
    }

    async loadFiles() {
        const tbody = document.getElementById('gitTableFiles');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">Loading recovered files...</td></tr>';

        try {
            let url = '/api/v1/git/files?page=1&limit=100';
            if (this.selectedRepoId) url += `&repository_id=${this.selectedRepoId}`;
            const res = await fetch(url).then(r => r.json());
            const items = res.data || [];
            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No files extracted yet. Select a repository or run a recovery job.</td></tr>';
                return;
            }

            items.forEach((f, idx) => { f._id = f.id || ('f_' + idx); this.recordsMap.set(String(f._id), f); });
            tbody.innerHTML = items.map(f => {
                const typeBadge = f.is_binary
                    ? `<span style="padding:2px 6px; background:rgba(100,116,139,0.2); color:#94a3b8; border-radius:4px; font-size:10px;">BINARY</span>`
                    : `<span style="padding:2px 6px; background:rgba(59,130,246,0.15); color:#60a5fa; border-radius:4px; font-size:10px;">SOURCE</span>`;

                const sensBadge = f.is_sensitive
                    ? `<span style="padding:2px 6px; background:rgba(239,68,68,0.2); color:#ef4444; border-radius:4px; font-size:10px; font-weight:bold; margin-left:4px;">⚠️ SENSITIVE</span>`
                    : '';

                const sizeKb = (f.file_size / 1024).toFixed(1);

                return `
                    <tr style="border-bottom:1px solid var(--border); font-size:12px;">
                        <td style="padding:10px; font-family:monospace; font-weight:600; color:var(--text);">${escapeHtml(f.file_path)}</td>
                        <td style="padding:10px;">${typeBadge} ${sensBadge}</td>
                        <td style="padding:10px;">${escapeHtml(f.language) || '<span style="color:var(--muted);">Text / Config</span>'}</td>
                        <td style="padding:10px; text-align:right;">${sizeKb} KB</td>
                        <td style="padding:10px; font-family:monospace; font-size:11px; color:var(--muted);">${(f.file_hash_sha1 || '').substring(0, 10)}...</td>
                        <td style="padding:10px; text-align:right;">
                            <button onclick="window.gitRecoveryManager.inspectRecordById('${escapeHtml(String(f._id))}', 'File Content: ' + escapeHtml(f.file_path || ''))"  style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Preview Content</button>
                        </td>
                    </tr>
                `;
            }).join('');
        } catch (e) {
            console.error("[GitRecovery] File load error:", e);
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading files.</td></tr>';
        }
    }

    async loadCommits() {
        const tbody = document.getElementById('gitTableCommits');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">Loading commit logs...</td></tr>';

        try {
            let url = '/api/v1/git/commits?page=1&limit=100';
            if (this.selectedRepoId) url += `&repository_id=${this.selectedRepoId}`;
            const res = await fetch(url).then(r => r.json());
            const items = res.data || [];
            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:var(--muted);">No commit history extracted yet.</td></tr>';
                return;
            }

            items.forEach((c, idx) => { c._id = c.commit_hash || ('c_' + idx); this.recordsMap.set(String(c._id), c); });
            tbody.innerHTML = items.map(c => `
                <tr style="border-bottom:1px solid var(--border); font-size:12px;">
                    <td style="padding:10px; font-family:monospace; color:#a855f7; font-weight:bold;">${(c.commit_hash || '').substring(0, 8)}</td>
                    <td style="padding:10px; font-weight:600; color:var(--text);">${escapeHtml(c.author_name) || 'Unknown'} <span style="color:var(--muted); font-size:11px;">(&lt;${escapeHtml(c.author_email) || 'none'}&gt;)</span></td>
                    <td style="padding:10px; color:var(--muted);">${c.commit_date || 'N/A'}</td>
                    <td style="padding:10px; color:var(--text); font-family:monospace;">${escapeHtml(c.commit_message) || ''}</td>
                    <td style="padding:10px; text-align:right;">
                        <button onclick="window.gitRecoveryManager.inspectRecordById('${escapeHtml(String(c._id))}', 'Commit: ' + escapeHtml(String(c.commit_hash || '').substring(0,8)))"  style="padding:4px 8px; background:var(--bg3); border:1px solid var(--border); border-radius:4px; color:var(--text); cursor:pointer; font-size:11px;">Inspect</button>
                    </td>
                </tr>
            `).join('');
        } catch (e) {
            console.error("[GitRecovery] Commit load error:", e);
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; padding:20px; color:#dc2626;">Error loading commit history.</td></tr>';
        }
    }

    async loadSecrets() {
        const tbody = document.getElementById('gitTableSecrets');
        if (!tbody) return;
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">Scanning for hardcoded secrets and credentials...</td></tr>';

        try {
            let url = '/api/v1/git/secrets?page=1&limit=100';
            if (this.selectedRepoId) url += `&repository_id=${this.selectedRepoId}`;
            const res = await fetch(url).then(r => r.json());
            const items = res.data || [];
            if (items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--muted);">No exposed secrets detected in current code or commit history.</td></tr>';
                return;
            }

            items.forEach((s, idx) => { s._id = s.id || ('s_' + idx); this.recordsMap.set(String(s._id), s); });
            tbody.innerHTML = items.map(s => {
                const sevColor = (s.severity && s.severity.toLowerCase() === 'critical') ? '#dc2626' : ((s.severity && s.severity.toLowerCase() === 'high') ? '#ea580c' : '#eab308');
                return `
                    <tr style="border-bottom:1px solid var(--border); font-size:12px;">
                        <td style="padding:10px;"><span style="padding:2px 8px; background:${sevColor}; color:#fff; border-radius:12px; font-weight:bold; font-size:10px;">${(s.severity || 'HIGH').toUpperCase()}</span></td>
                        <td style="padding:10px; font-weight:bold; color:var(--text);">${escapeHtml(s.secret_type)}</td>
                        <td style="padding:10px; font-family:monospace; color:#60a5fa;">${escapeHtml(s.file_path)}:L${s.line_number}</td>
                        <td style="padding:10px; font-family:monospace; background:rgba(0,0,0,0.2); padding:6px; border-radius:4px;">${escapeHtml(s.secret_value)}</td>
                        <td style="padding:10px; font-family:monospace; color:var(--muted);">${s.commit_hash ? s.commit_hash.substring(0,8) : 'Working Tree'}</td>
                        <td style="padding:10px; text-align:right;">
                            <button onclick="window.gitRecoveryManager.inspectRecordById('${escapeHtml(String(s._id))}', 'Exposed Secret Evidence')"  style="padding:4px 8px; background:#dc2626; border:none; border-radius:4px; color:#fff; cursor:pointer; font-size:11px; font-weight:bold;">Evidence</button>
                        </td>
                    </tr>
                `;
            }).join('');
        } catch (e) {
            console.error("[GitRecovery] Secret load error:", e);
            tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; padding:20px; color:#dc2626;">Error loading secrets.</td></tr>';
        }
    }

    async loadTree() {
        const container = document.getElementById('gitTreeContainer');
        if (!container) return;

        if (!this.selectedRepoId) {
            container.innerHTML = '<div style="text-align:center; padding:40px; color:var(--muted);">Please click "Tree View" on a recovered repository in the Repositories tab first to browse its directory structure.</div>';
            return;
        }

        container.innerHTML = '<div style="padding:20px; color:var(--muted);">Loading repository tree structure...</div>';
        try {
            const res = await fetch(`/api/v1/git/${this.selectedRepoId}`).then(r => r.json());
            const treeData = res.tree_view || [];
            const repo = res.repository || {};

            let headerHtml = `
                <div style="padding:12px; background:var(--bg3); border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <span style="font-weight:bold; color:var(--text); font-size:14px;">📁 ${repo.repository_url || 'Recovered Repository'}</span>
                        <span style="font-size:12px; color:var(--muted); margin-left:12px;">(${repo.files_count} files, ${repo.commits_count} commits)</span>
                    </div>
                    <div>
                        <button onclick="window.gitRecoveryManager.downloadZipById('${escapeHtml(String(repo.id))}')" style="padding:4px 10px; background:#3b82f6; border:none; border-radius:4px; color:#fff; font-weight:bold; font-size:11px; cursor:pointer;">📦 Download Full ZIP Archive</button>
                    </div>
                </div>
            `;

            if (treeData.length === 0) {
                container.innerHTML = headerHtml + '<div style="padding:20px; color:var(--muted);">No tree items recovered for this repository.</div>';
                return;
            }

            const treeHtml = this.renderTreeNodes(treeData, 0);
            container.innerHTML = headerHtml + `<div style="padding:16px; font-family:monospace; font-size:12px;">${treeHtml}</div>`;
        } catch (e) {
            console.error("[GitRecovery] Tree load error:", e);
            container.innerHTML = '<div style="padding:20px; color:#dc2626;">Error rendering directory tree.</div>';
        }
    }

    renderTreeNodes(nodes, indentLevel) {
        if (!nodes || nodes.length === 0) return '';
        const sorted = nodes.slice().sort((a, b) => {
            if (a.type === 'directory' && b.type !== 'directory') return -1;
            if (a.type !== 'directory' && b.type === 'directory') return 1;
            return a.name.localeCompare(b.name);
        });

        return sorted.map((node, i) => {
            const indent = '  '.repeat(indentLevel);
            if (node.type === 'directory') {
                const nodeId = `folder_${Math.random().toString(36).substring(2, 9)}`;
                const childrenHtml = this.renderTreeNodes(node.children, indentLevel + 1);
                return `
                    <div style="margin:4px 0;">
                        <div onclick="const c=document.getElementById('${nodeId}'); c.style.display=c.style.display==='none'?'block':'none';" style="cursor:pointer; color:#eab308; font-weight:bold; padding:2px 4px; border-radius:4px;">
                            ${indent}📁 <span>${node.name}/</span>
                        </div>
                        <div id="${nodeId}" style="display:block; margin-left:12px; border-left:1px dashed var(--border); padding-left:8px;">
                            ${childrenHtml}
                        </div>
                    </div>
                `;
            } else {
                const sizeStr = node.size ? `(${(node.size/1024).toFixed(1)} KB)` : '';
                const sensBadge = node.is_sensitive ? `<span style="color:#ef4444; font-weight:bold; font-size:10px; margin-left:6px;">⚠️ SENSITIVE</span>` : '';
                const binBadge = node.is_binary ? `<span style="color:#94a3b8; font-size:10px; margin-left:6px;">[BINARY]</span>` : '';
                return `
                    <div style="margin:2px 0; padding:2px 4px; display:flex; justify-content:space-between; align-items:center; border-radius:4px; hover:{background:var(--bg3)};">
                        <div>
                            ${indent}📄 <span style="color:var(--text); cursor:pointer;" onclick='window.gitRecoveryManager.inspectRecord(${JSON.stringify(node).replace(/'/g, "&#39;")}, "File: ${node.path}")'>${node.name}</span>
                            <span style="color:var(--muted); font-size:11px; margin-left:6px;">${sizeStr}</span>
                            ${sensBadge} ${binBadge}
                        </div>
                        <div>
                            <button onclick='window.gitRecoveryManager.inspectRecord(${JSON.stringify(node).replace(/'/g, "&#39;")}, "File Preview: ${node.path}")' style="padding:2px 6px; background:var(--bg3); border:1px solid var(--border); border-radius:3px; color:var(--text); cursor:pointer; font-size:10px;">Preview</button>
                        </div>
                    </div>
                `;
            }
        }).join('');
    }

    exploreRepository(repoId, repoUrl) {
        this.selectedRepoId = repoId;
        this.switchSubTab('tree');
    }

    async downloadZip(repoId) {
        window.open(`/api/v1/git/download/zip/${repoId}`, '_blank');
    }

    async deleteRepository(repoId) {
        if (!confirm("Are you sure you want to delete this recovered repository and all its files, commit history, and findings?")) return;
        try {
            await fetch(`/api/v1/git/${repoId}`, { method: 'DELETE' });
            this.loadDashboard();
        } catch (e) {
            console.error("[GitRecovery] Delete error:", e);
        }
    }

    async startScan() {
        const tool = document.getElementById('gitScanTool') ? document.getElementById('gitScanTool').value : 'git_dumper';
        const target = document.getElementById('gitScanTarget') ? document.getElementById('gitScanTarget').value : 'http://example.com/.git';
        const threads = document.getElementById('gitCfgThreads') ? parseInt(document.getElementById('gitCfgThreads').value) : 10;
        const timeout = document.getElementById('gitCfgTimeout') ? parseInt(document.getElementById('gitCfgTimeout').value) : 120;
        const recoverDeleted = document.getElementById('gitCfgRecoverDeleted') ? document.getElementById('gitCfgRecoverDeleted').checked : true;
        const extractObjects = document.getElementById('gitCfgExtractObjects') ? document.getElementById('gitCfgExtractObjects').checked : true;
        const generateZip = document.getElementById('gitCfgGenerateZip') ? document.getElementById('gitCfgGenerateZip').checked : true;

        const options = {
            target: target,
            project_id: 'default',
            threads: threads,
            timeout: timeout,
            recover_deleted: recoverDeleted,
            extract_objects: extractObjects,
            generate_zip_archive: generateZip
        };

        try {
            this.updateStatusText("Launching Git Exposure & Repository Recovery scan...");
            this.logExecution(`[INIT] POST /api/v1/git/start -> Tool: ${tool}, Target: ${target}`);
            document.getElementById('gitBtnResume') && (document.getElementById('gitBtnResume').style.display = 'none');
            document.getElementById('gitBtnPause') && (document.getElementById('gitBtnPause').style.display = 'inline-block');

            const res = await fetch('/api/v1/git/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ tool: tool, options: options })
            }).then(r => r.json());

            if (res.job_id) {
                this.currentJobId = res.job_id;
                this.updateStatusText(`Job ${res.job_id} running (${tool})...`);
            } else {
                this.updateStatusText(`Error starting scan: ${res.detail || 'Unknown error'}`);
            }
        } catch (e) {
            console.error("[GitRecovery] Start scan error:", e);
            this.updateStatusText("Execution error starting Git recovery.");
        }
    }

    async pauseScan() {
        if (!this.currentJobId) return;
        try {
            await fetch(`/api/v1/git/jobs/${this.currentJobId}/pause`, { method: 'POST' });
            this.isPaused = true;
            document.getElementById('gitBtnPause').style.display = 'none';
            document.getElementById('gitBtnResume').style.display = 'inline-block';
            this.updateStatusText("Scan paused.");
        } catch (e) {
            console.error("[GitRecovery] Pause error:", e);
        }
    }

    async resumeScan() {
        if (!this.currentJobId) return;
        try {
            await fetch(`/api/v1/git/jobs/${this.currentJobId}/resume`, { method: 'POST' });
            this.isPaused = false;
            document.getElementById('gitBtnResume').style.display = 'none';
            document.getElementById('gitBtnPause').style.display = 'inline-block';
            this.updateStatusText("Scan running...");
        } catch (e) {
            console.error("[GitRecovery] Resume error:", e);
        }
    }

    async cancelScan() {
        if (!this.currentJobId) return;
        try {
            await fetch('/api/v1/git/stop', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ job_id: this.currentJobId })
            });
            this.currentJobId = null;
            this.updateStatusText("Scan cancelled.");
            this.updateProgressBar(0);
            document.getElementById('gitBtnPause').style.display = 'inline-block';
            document.getElementById('gitBtnResume').style.display = 'none';
        } catch (e) {
            console.error("[GitRecovery] Cancel error:", e);
        }
    }

    async retryScan() {
        if (this.currentJobId) {
            await this.startScan();
        } else {
            this.startScan();
        }
    }

    async ingestUpstreamRoutes() {
        try {
            this.updateStatusText("Checking discovered API routes & web assets for exposed .git folders...");
            const res = await fetch('/api/v1/git/ingest-upstream', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ project_id: 'default' })
            }).then(r => r.json());

            this.logExecution(`[INGEST] Found ${res.candidates_found || 0} Git recovery candidates from upstream discovery.`);
            if (res.candidates_found > 0) {
                this.updateStatusText(`Ingested ${res.candidates_found} Git recovery candidates.`);
                this.loadRepositories();
            } else {
                this.updateStatusText(`No new .git exposure candidates found in upstream API routes.`);
            }
        } catch (e) {
            console.error("[GitRecovery] Ingest error:", e);
        }
    }

    updateProgressBar(pct) {
        const bar = document.getElementById('gitProgressBar');
        if (bar) bar.style.width = `${pct}%`;
    }

    updateStatusText(text) {
        const st = document.getElementById('gitStatusText');
        if (st) st.textContent = text;
    }

    logExecution(msg) {
        const logBox = document.getElementById('gitExecutionLog');
        if (logBox) {
            const timeStr = new Date().toLocaleTimeString();
            logBox.textContent = `[${timeStr}] ${msg}\n` + logBox.textContent;
        }
    }

    inspectRecord(data, title) {
        const modal = document.getElementById('gitInspectModal');
        const contentBox = document.getElementById('gitInspectContent');
        const titleBox = document.getElementById('gitInspectTitle');
        if (!modal || !contentBox) return;

        if (titleBox) titleBox.textContent = title || "Repository / File Inspection";

        if (data.preview || data.content_preview) {
            contentBox.textContent = data.preview || data.content_preview;
        } else if (typeof data === 'string') {
            contentBox.textContent = data;
        } else {
            contentBox.textContent = JSON.stringify(data, null, 2);
        }
        modal.style.display = 'flex';
    }

    closeInspectModal() {
        const modal = document.getElementById('gitInspectModal');
        if (modal) modal.style.display = 'none';
    }
}

window.gitRecoveryManager = new GitRecoveryManager();
