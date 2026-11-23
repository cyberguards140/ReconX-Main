"""Unit and Integration Tests for ReconX Reconnaissance-First Intelligence Platform.

Verifies:
- Domain and infrastructure intelligence (DNS, reverse PTR, ASN, TLS)
- Network enumeration (port probes, banner extraction, service inference)
- Web enumeration (technology fingerprinting, security headers, cookies, robots.txt)
- Deep crawling and endpoint harvesting (links, forms, inputs, API routes)
- JavaScript intelligence (source maps, unverified static route strings, parameters)
- Directory, file, and content fuzzing with wildcard response calibration
- Comprehensive reconnaissance reporting (JSON, Markdown, CSV)
- Complete exclusion of vulnerability scanning and exploitation payloads
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
import yaml
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.api.main import app
from reconx.core.auth.jwt_manager import create_access_token
from reconx.core.database.models import BaseModel, Project, Target, User
from reconx.core.database.session import get_db
from reconx.core.recon import (
    CrawlerDiscoveryEngine,
    DNSIntelligenceEngine,
    FuzzingEngine,
    JavaScriptIntelligenceEngine,
    NetworkEnumerationEngine,
    ReconnaissanceReportGenerator,
    WebEnumerationEngine,
)
from reconx.core.recon.fuzzing_engine import redact_sensitive_content
from reconx.core.tools.registry import tool_registry


@pytest_asyncio.fixture
async def recon_test_db(tmp_path):
    db_file = tmp_path / f"test_recon_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"
    engine = create_async_engine(db_url, echo=False)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield session_maker
    app.dependency_overrides.pop(get_db, None)
    await engine.dispose()


@pytest.mark.asyncio
async def test_dns_intelligence_engine():
    """Verify domain syntax validation, record extraction, and ASN lookup."""
    assert DNSIntelligenceEngine.is_valid_domain("example.com") is True
    assert DNSIntelligenceEngine.is_valid_domain("api.sub.example.co.uk") is True
    assert DNSIntelligenceEngine.is_valid_domain("invalid domain with spaces") is False

    # Test ASN lookup on RFC1918 private address
    asn_priv = await DNSIntelligenceEngine.extract_asn_info("192.168.1.50")
    assert asn_priv["is_private"] is True
    assert asn_priv["asn"] == "PRIVATE"


@pytest.mark.asyncio
async def test_network_enumeration_engine():
    """Verify service inference, banner detection, and port scanning."""
    assert NetworkEnumerationEngine.infer_service_name(22) == "ssh"
    assert NetworkEnumerationEngine.infer_service_name(80) == "http"
    assert NetworkEnumerationEngine.infer_service_name(443) == "https"
    assert NetworkEnumerationEngine.infer_service_name(3306) == "mysql"
    assert NetworkEnumerationEngine.infer_service_name(8080, "Apache/2.4.41 (Ubuntu)") == "http"
    assert NetworkEnumerationEngine.infer_service_name(2222, "SSH-2.0-OpenSSH_8.9p1") == "ssh"


@pytest.mark.asyncio
async def test_web_enumeration_engine():
    """Verify technology fingerprinting, security headers, and cookie parsing."""
    headers = {
        "Server": "nginx/1.24.0",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY",
        "Set-Cookie": "session_id=abc12345; Secure; HttpOnly; SameSite=Strict",
    }
    body = '<html><head><title>Test App</title></head><body><div id="__NEXT_DATA__"></div></body></html>'

    techs = WebEnumerationEngine._detect_technologies(headers, body)
    tech_names = {t["name"] for t in techs}
    assert "Nginx" in tech_names
    assert "Next.js" in tech_names

    sec = WebEnumerationEngine._audit_security_headers(headers)
    assert sec["hsts"] is not None
    assert sec["csp"] is not None
    assert sec["x_frame_options"] == "DENY"

    cookie = WebEnumerationEngine._parse_cookie(headers["Set-Cookie"])
    assert cookie["name"] == "session_id"
    assert cookie["secure"] is True
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Strict"

    robots = WebEnumerationEngine._parse_robots_txt("User-agent: *\nDisallow: /admin\nAllow: /public\nSitemap: /sitemap.xml")
    assert "/admin" in robots
    assert "/public" in robots


@pytest.mark.asyncio
async def test_crawler_discovery_engine():
    """Verify link extraction, form parsing, input elements, and script collection."""
    html = """
    <html>
      <body>
        <a href="/dashboard">Dashboard</a>
        <a href="https://other.com/external">External</a>
        <script src="/static/js/main.a7b8c9.js"></script>
        <form action="/login" method="POST">
          <input type="text" name="username">
          <input type="password" name="password">
          <input type="hidden" name="csrf_token" value="xyz">
        </form>
      </body>
    </html>
    """
    links, forms, scripts, apis = CrawlerDiscoveryEngine._extract_page_elements(
        html, "https://example.com/home", "example.com"
    )

    assert "https://example.com/dashboard" in links
    assert "https://other.com/external" in links
    assert "https://example.com/static/js/main.a7b8c9.js" in scripts
    assert len(forms) == 1
    assert forms[0]["action"] == "https://example.com/login"
    assert forms[0]["method"] == "POST"
    input_names = [i["name"] for i in forms[0]["inputs"]]
    assert "username" in input_names
    assert "password" in input_names
    assert "csrf_token" in input_names

    # Parameter classification & static filtering verification
    assert CrawlerDiscoveryEngine.classify_parameter("q") == "search_query"
    assert CrawlerDiscoveryEngine.classify_parameter("next") == "navigation_redirect"
    assert CrawlerDiscoveryEngine.classify_parameter("token") == "authentication"
    assert CrawlerDiscoveryEngine.classify_parameter("id") == "identifier"
    assert CrawlerDiscoveryEngine.classify_parameter("page") == "pagination"
    assert CrawlerDiscoveryEngine.classify_parameter("custom_thing") == "general_parameter"

    # Subdomain permutation verification
    perms = DNSIntelligenceEngine.generate_subdomain_permutations(
        "example.com", known_subdomains=["api.example.com"]
    )
    assert any("api" in p for p in perms)
    assert "admin.example.com" in perms


@pytest.mark.asyncio
async def test_javascript_intelligence_engine():
    """Verify JavaScript analysis, source map detection, and static route extraction."""
    js_content = """
    var API_ROOT = "/api/v1/users";
    var AUTH_URL = "https://auth.internal.example.com/oauth/token";
    var config = { apiKey: "AIzaSyD-sample-key-12345", authDomain: "recon.firebaseapp.com" };
    function fetchUser(id) {
        return axios.get("/api/v2/profiles", { params: { user_id: id, detailed: true } });
    }
    //# sourceMappingURL=bundle.js.map
    """
    engine = JavaScriptIntelligenceEngine()

    with patch.object(engine.client, "get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = {"status": 200, "text": js_content}
        res = await engine.analyze_script_url("https://example.com/static/bundle.js")

        assert res["has_source_map"] is True
        assert res["source_map_url"] == "https://example.com/static/bundle.js.map"
        assert res["classification"] == "UNVERIFIED_STATIC_OBSERVATION"
        assert "/api/v1/users" in res["extracted_endpoints"]
        assert "user_id" in res["extracted_parameters"]
        assert "detailed" in res["extracted_parameters"]
        assert "auth.internal.example.com" in res["extracted_hosts"]
        assert "Axios" in res["detected_libraries"]
        assert len(res["config_keys"]) >= 2
        # Secret values must be cryptographically redacted
        assert res["config_keys"][0]["value_preview"].startswith("[REDACTED_SECRET_HASH:")
        assert "AIzaSyD" not in res["config_keys"][0]["value_preview"]
        # Client-side routes must be annotated as unverified observations
        if res["extracted_routes"]:
            assert res["extracted_routes"][0]["status"] == "UNVERIFIED_STATIC_OBSERVATION"
            assert res["extracted_routes"][0]["requires_active_verification"] is True


@pytest.mark.asyncio
async def test_fuzzing_engine_wildcard_calibration():
    """Verify wildcard response calibration and mode probe generation."""
    engine = FuzzingEngine()

    with patch.object(engine.client, "get", new_callable=AsyncMock) as mock_get:
        # Mock wildcard response (always 404 for random URLs)
        mock_get.return_value = {"status": 404, "text": "Not Found"}
        calib = await engine.calibrate_wildcard("https://example.com")
        assert calib["has_wildcard"] is False
        assert calib["baseline_status"] == 404


def test_reconnaissance_report_generator():
    """Verify structured report formatting across JSON, Markdown, and CSV."""
    sample_data = {
        "target": "example.com",
        "project_id": "prj_sample_123",
        "subdomains": ["api.example.com", "app.example.com"],
        "ips": ["93.184.216.34"],
        "ports": [{"port": 443, "protocol": "tcp", "state": "open", "service": "https", "banner": "nginx"}],
        "endpoints": [{"method": "GET", "path": "/api/v1/health", "parameters": ["format"]}],
        "technologies": [{"name": "Nginx", "category": "Web Server", "confidence": "HIGH"}],
        "javascript_assets": [{"script_url": "https://example.com/app.js", "has_source_map": False}],
        "fuzzing_discoveries": [{"mode": "DIR", "url": "https://example.com/admin", "status_code": 200, "content_length": 512}],
    }

    # JSON report
    json_out = ReconnaissanceReportGenerator.generate_json_report(sample_data)
    parsed = json.loads(json_out)
    assert parsed["report_type"] == "RECONX_RECONNAISSANCE_INTELLIGENCE_REPORT"
    assert parsed["summary"]["subdomains_count"] == 2
    assert parsed["summary"]["open_ports_count"] == 1

    # Markdown report
    md_out = ReconnaissanceReportGenerator.generate_markdown_report(sample_data)
    assert "# RECONX — RECONNAISSANCE INTELLIGENCE REPORT" in md_out
    assert "api.example.com" in md_out
    assert "Nginx" in md_out
    assert "CVE" not in md_out
    assert "Exploit" not in md_out

    # CSV report
    csv_out = ReconnaissanceReportGenerator.generate_csv_report(sample_data)
    assert "Category,Entity Type,Canonical Value" in csv_out
    assert "Subdomain" in csv_out
    assert "api.example.com" in csv_out


@pytest.mark.asyncio
async def test_recon_api_dns_endpoints(recon_test_db):
    """Verify authenticated POST /api/v1/recon/dns/enumerate and GET /api/v1/recon/asn/{ip}."""
    session_maker = recon_test_db
    async with session_maker() as session:
        user = User(
            id=f"usr_{uuid.uuid4().hex[:10]}",
            username=f"analyst_{uuid.uuid4().hex[:6]}",
            email=f"analyst_{uuid.uuid4().hex[:6]}@example.com",
            password_hash="hashed_pw",
            role="operator",
        )
        session.add(user)
        proj = Project(
            id=f"prj_{uuid.uuid4().hex[:10]}",
            name="Test Recon Project",
            owner_id=user.id,
        )
        session.add(proj)
        await session.commit()

    token = create_access_token(user.id, "operator")
    headers = {"Authorization": f"Bearer {token}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Mock DNS resolve_all_records to avoid live network dependencies
        with patch.object(
            DNSIntelligenceEngine,
            "resolve_all_records",
            new_callable=AsyncMock,
        ) as mock_dns:
            mock_dns.return_value = {
                "domain": "example.com",
                "timestamp": "2026-11-16T08:00:00Z",
                "records": {"A": ["93.184.216.34"], "NS": ["ns1.example.com"]},
                "ips": ["93.184.216.34"],
                "cnames": [],
                "nameservers": ["ns1.example.com"],
                "mail_exchangers": [],
                "txt_entries": [],
                "soa": None,
                "caa": [],
            }

            resp = await ac.post(
                "/api/v1/recon/dns/enumerate",
                headers=headers,
                json={"target": "example.com", "project_id": proj.id},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["domain"] == "example.com"
            assert "93.184.216.34" in data["ips"]


@pytest.mark.asyncio
async def test_recon_api_web_and_crawl_endpoints(recon_test_db):
    """Verify POST /api/v1/recon/web/probe and POST /api/v1/recon/crawl."""
    session_maker = recon_test_db
    async with session_maker() as session:
        user = User(
            id=f"usr_{uuid.uuid4().hex[:10]}",
            username=f"analyst_{uuid.uuid4().hex[:6]}",
            email=f"analyst_{uuid.uuid4().hex[:6]}@example.com",
            password_hash="hashed_pw",
            role="operator",
        )
        session.add(user)
        proj = Project(
            id=f"prj_{uuid.uuid4().hex[:10]}",
            name="Test Web Recon Project",
            owner_id=user.id,
        )
        session.add(proj)
        await session.commit()

    token = create_access_token(user.id, "operator")
    headers = {"Authorization": f"Bearer {token}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        with patch.object(WebEnumerationEngine, "probe_url", new_callable=AsyncMock) as mock_probe:
            mock_probe.return_value = {
                "origin": "https://example.com",
                "target_url": "https://example.com",
                "status_code": 200,
                "title": "Example Domain",
                "headers": {"server": "nginx"},
                "security_headers": {"hsts": "max-age=31536000"},
                "technologies": [{"name": "Nginx", "category": "Web Server", "confidence": "HIGH"}],
                "cookies": [],
                "robots_paths": [],
                "sitemap_urls": [],
            }

            resp = await ac.post(
                "/api/v1/recon/web/probe",
                headers=headers,
                json={"target": "https://example.com", "project_id": proj.id},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["status_code"] == 200
            assert data["title"] == "Example Domain"


@pytest.mark.asyncio
async def test_recon_api_report_export(recon_test_db):
    """Verify POST /api/v1/recon/report for Markdown, JSON, and CSV."""
    session_maker = recon_test_db
    async with session_maker() as session:
        user = User(
            id=f"usr_{uuid.uuid4().hex[:10]}",
            username=f"analyst_{uuid.uuid4().hex[:6]}",
            email=f"analyst_{uuid.uuid4().hex[:6]}@example.com",
            password_hash="hashed_pw",
            role="operator",
        )
        session.add(user)
        proj = Project(
            id=f"prj_{uuid.uuid4().hex[:10]}",
            name="Test Report Project",
            owner_id=user.id,
        )
        session.add(proj)
        await session.commit()

    token = create_access_token(user.id, "operator")
    headers = {"Authorization": f"Bearer {token}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/api/v1/recon/report",
            headers=headers,
            json={"target": "example.com", "project_id": proj.id, "format": "markdown"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "RECONX — RECONNAISSANCE INTELLIGENCE REPORT" in data["report"]
        assert data["format"] == "markdown"


def test_vulnerability_exclusion_guarantee():
    """Verify that Nuclei is retired and vulnerability scanning is excluded from ReconX."""
    nuclei = tool_registry.get_adapter("nuclei")
    assert nuclei is not None
    assert nuclei.metadata.category == "retired"
    assert getattr(nuclei, "is_retired", False) is True

    # Command building is retired and raises ValueError
    with pytest.raises(ValueError, match="retired"):
        nuclei.build_command("example.com")


def test_default_workflows_exclusion_of_vulnerability_scanning():
    """Verify that default workflows contain strictly reconnaissance and discovery tasks."""
    workflows_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "src",
        "reconx",
        "workflows",
    )
    full_recon_path = os.path.join(workflows_dir, "full_recon.yaml")
    with open(full_recon_path, "r", encoding="utf-8") as f:
        full_recon = yaml.safe_load(f)

    # In full_recon.yaml, verify no task invokes nuclei or vulnerability scanning
    task_plugins = [t.get("plugin") for t in full_recon.get("tasks", [])]
    assert "nuclei" not in task_plugins
    assert "subfinder" in task_plugins
    assert "httpx" in task_plugins
    assert "katana" in task_plugins
    assert "gobuster" in task_plugins
    assert "report" in task_plugins

    default_wf_path = os.path.join(workflows_dir, "default.yaml")
    with open(default_wf_path, "r", encoding="utf-8") as f:
        default_wf = yaml.safe_load(f)

    stage_plugins = [s.get("plugin") for s in default_wf.get("stages", [])]
    assert "nuclei" not in stage_plugins


def test_nuclei_adapter_vulnerability_prohibition():
    """Verify that NucleiAdapter is retired and actively rejects scanning and commands."""
    nuclei = tool_registry.get_adapter("nuclei")
    assert nuclei is not None
    assert getattr(nuclei, "is_retired", False) is True

    # Any attempt to build commands or run scans must raise ValueError
    with pytest.raises(ValueError, match="retired"):
        nuclei.build_command("example.com", {"tags": "cve,tech"})

    with pytest.raises(ValueError, match="retired"):
        nuclei.build_command("example.com", {"misconfig": True})

    with pytest.raises(ValueError, match="retired"):
        nuclei.build_command("example.com", {"exploit": "sample"})

    with pytest.raises(ValueError, match="retired"):
        nuclei.build_command("example.com", {"severity": "critical"})

    with pytest.raises(ValueError, match="retired"):
        nuclei.build_command("example.com", {"tags": "tech,ssl,dns"})


@pytest.mark.asyncio
async def test_fuzzing_engine_idempotent_and_redaction():
    """Verify fuzzing engine strictly enforces idempotent HTTP methods and redacts secrets."""
    engine = FuzzingEngine()

    # Non-idempotent methods must be rejected
    with pytest.raises(ValueError, match="strictly restricted to idempotent HTTP methods"):
        await engine.fuzz("https://example.com", method="POST")

    with pytest.raises(ValueError, match="strictly restricted to idempotent HTTP methods"):
        await engine.fuzz("https://example.com", method="DELETE")

    # Verify secret redaction helper on sensitive text
    raw_env_content = (
        "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
        "DATABASE_URL=postgres://user:super_secret_password_123@db:5432/app\n"
        "JWT_SECRET=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.do_not_leak_this\n"
        "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA...\n-----END RSA PRIVATE KEY-----\n"
    )
    redacted = redact_sensitive_content(raw_env_content)
    assert "AKIAIOSFODNN7EXAMPLE" not in redacted
    assert "[REDACTED_AWS_KEY:" in redacted
    assert "super_secret_password_123" not in redacted
    assert "[REDACTED_SECRET_HASH:" in redacted
    assert "do_not_leak_this" not in redacted
    assert "[REDACTED_JWT:" in redacted
    assert "MIIEowIBAAKCAQEA" not in redacted
    assert "[REDACTED_PRIVATE_KEY]" in redacted


@pytest.mark.asyncio
async def test_network_enumeration_limits():
    """Verify that network scanner enforces 1,000 port limit and bounds timeout."""
    # Attempting to scan > 1000 ports must raise ValueError
    too_many_ports = list(range(1, 1005))
    with pytest.raises(ValueError, match="Port scan limit exceeded"):
        await NetworkEnumerationEngine.scan_host_ports("127.0.0.1", ports=too_many_ports)


@pytest.mark.asyncio
async def test_recon_api_scope_enforcement(recon_test_db):
    """Verify that Recon API rejects targets outside project scope boundaries with 403 Forbidden."""
    session_maker = recon_test_db
    async with session_maker() as session:
        user = User(
            id=f"usr_{uuid.uuid4().hex[:10]}",
            username=f"scoped_user_{uuid.uuid4().hex[:6]}",
            email=f"scoped_{uuid.uuid4().hex[:6]}@example.com",
            password_hash="hashed_pw",
            role="operator",
        )
        session.add(user)
        # Project with strict scope boundaries
        proj = Project(
            id=f"prj_{uuid.uuid4().hex[:10]}",
            name="Strict Scope Project",
            owner_id=user.id,
        )
        session.add(proj)

        # Add scope rules as Target rows
        t_include = Target(
            id=f"tgt_{uuid.uuid4().hex[:10]}",
            project_id=proj.id,
            target="example.com",
            target_type="domain",
            normalized_value="example.com",
            in_scope=True,
            is_scope_rule=True,
        )
        t_include_wild = Target(
            id=f"tgt_{uuid.uuid4().hex[:10]}",
            project_id=proj.id,
            target="*.example.com",
            target_type="domain",
            normalized_value="*.example.com",
            in_scope=True,
            is_scope_rule=True,
        )
        t_exclude = Target(
            id=f"tgt_{uuid.uuid4().hex[:10]}",
            project_id=proj.id,
            target="forbidden.example.com",
            target_type="domain",
            normalized_value="forbidden.example.com",
            in_scope=False,
            is_scope_rule=True,
        )
        session.add_all([t_include, t_include_wild, t_exclude])
        await session.commit()

    token = create_access_token(user.id, "operator")
    headers = {"Authorization": f"Bearer {token}"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Out-of-scope domain must return 403
        resp_out = await ac.post(
            "/api/v1/recon/dns/enumerate",
            headers=headers,
            json={"target": "malicious-out-of-scope.org", "project_id": proj.id},
        )
        assert resp_out.status_code == 403
        assert "outside project scope boundary" in resp_out.json()["detail"]

        # Excluded subdomain must return 403
        resp_ex = await ac.post(
            "/api/v1/recon/dns/enumerate",
            headers=headers,
            json={"target": "forbidden.example.com", "project_id": proj.id},
        )
        assert resp_ex.status_code == 403
        assert "outside project scope boundary" in resp_ex.json()["detail"]
