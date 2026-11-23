"""Adversarial Red-Team & Security Hardening Verification Suite.

Validates that all security gates resist bypass attempts:
1. Registration Privilege Escalation Denial (No admin self-registration).
2. Cross-User / Cross-Project Data Isolation (Assets, Findings, Reports, Scans, Jobs).
3. SSRF Target Ingestion Rejection (Loopback, Link-Local, Cloud Metadata, Localhost).
4. SSRF Redirect Evasion Blocking in HttpClient.
5. Scope Boundary Evasion Hardening (Suffix and URL path boundary spoofing).
6. WebSocket Authentication & Stream Authorization (WS 1008 Policy Violation).
7. Fallback Transparency (Proper execution_mode and capability_level).
8. OS Process Tree Cleanup.
"""

import asyncio
import os
import sys
from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from reconx.api.routes.admin import router as admin_router
from reconx.api.routes.assets import router as assets_router
from reconx.api.routes.auth import router as auth_router
from reconx.api.routes.reports import router as reports_router
from reconx.api.routes.tools import router as tools_router
from reconx.api.routes.users import router as users_router
from reconx.api.routes.workspace import router as workspace_router
from reconx.api.websocket import router as ws_router
from reconx.core.auth.jwt_manager import create_access_token
from reconx.core.database.base import BaseModel
from reconx.core.database.models import (
    Asset,
    Finding,
    Job,
    Project,
    Scan,
    SeverityEnum,
    Target,
    User,
)
from reconx.core.database.session import get_db
from reconx.core.exceptions.errors import HttpError
from reconx.core.jobs.process_manager import ProcessManager
from reconx.core.jobs.queue import QueuedJob
from reconx.core.scope import (
    NormalizedTarget,
    TargetValidationError,
    normalize_target,
    scope_allows,
)
from reconx.core.tools.registry import tool_registry
from reconx.core.utils.http_client import HttpClient, is_private_ip, resolve_and_check_ssrf

# ---------------------------------------------------------------------------
# Test Application & Fixtures
# ---------------------------------------------------------------------------
test_engine = create_async_engine(
    "sqlite+aiosqlite:///file:memdb_redteam?mode=memory&cache=shared&uri=true", future=True
)
TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)

redteam_app = FastAPI()
redteam_app.include_router(auth_router)
redteam_app.include_router(users_router)
redteam_app.include_router(admin_router)
redteam_app.include_router(workspace_router)
redteam_app.include_router(assets_router)
redteam_app.include_router(reports_router)
redteam_app.include_router(tools_router)
redteam_app.include_router(ws_router)


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


redteam_app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_redteam_db():
    import reconx.core.database.session as session_mod
    import reconx.core.jobs.worker as worker_mod

    orig_factory = session_mod.async_session_factory
    session_mod.async_session_factory = TestSessionLocal
    worker_mod.async_session_factory = TestSessionLocal

    async with test_engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.drop_all)

    session_mod.async_session_factory = orig_factory
    worker_mod.async_session_factory = orig_factory


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=redteam_app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


# ===========================================================================
# Gate 1: Registration Privilege Escalation Denial
# ===========================================================================
@pytest.mark.asyncio
async def test_gate1_registration_admin_denied_with_403(client: AsyncClient):
    """Attempting self-registration with role='admin' must be rejected with 403 Forbidden."""
    res = await client.post(
        "/auth/register",
        json={
            "username": "hacker_admin",
            "email": "hacker@domain.com",
            "password": "Password1234!",
            "role": "admin",
        },
    )
    assert res.status_code == 403
    assert "Registration as admin is forbidden" in res.json()["detail"]


@pytest.mark.asyncio
async def test_gate1_registration_invalid_role_denied_with_422(client: AsyncClient):
    """Attempting self-registration with non-whitelisted roles must return 422."""
    for bad_role in ["superuser", "root", "wheel", "SYSTEM"]:
        res = await client.post(
            "/auth/register",
            json={
                "username": f"user_{bad_role.lower()}",
                "email": f"{bad_role.lower()}@domain.com",
                "password": "Password1234!",
                "role": bad_role,
            },
        )
        assert res.status_code == 422
        assert "invalid" in res.json()["detail"].lower() and "role" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_gate1_legitimate_registration_and_admin_role_promotion(client: AsyncClient):
    """Operator self-registration succeeds; unauthenticated/operator role promotion fails; admin succeeds."""
    # 1. Register operator legitimately
    op_res = await client.post(
        "/auth/register",
        json={
            "username": "legit_operator",
            "email": "operator@domain.com",
            "password": "Password1234!",
            "role": "operator",
        },
    )
    assert op_res.status_code == 201
    user_id = op_res.json()["id"]

    # Login as operator
    login_res = await client.post(
        "/auth/login",
        data={"username": "legit_operator", "password": "Password1234!"},
    )
    op_token = login_res.json()["access_token"]

    # 2. Operator attempts to promote self to admin -> 403 Forbidden
    promote_attempt = await client.patch(
        f"/users/{user_id}/role",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"role": "admin"},
    )
    assert promote_attempt.status_code == 403

    # 3. Seed an active admin user in database and create legitimate admin token
    async with TestSessionLocal() as session:
        admin_user = User(
            id="super_admin_id",
            username="superadmin",
            email="admin@reconx.local",
            password_hash="hash",
            role="admin",
            is_active=True,
        )
        session.add(admin_user)
        await session.commit()

    admin_token = create_access_token("super_admin_id", role="admin")
    promote_success = await client.patch(
        f"/users/{user_id}/role",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "admin"},
    )
    assert promote_success.status_code == 200
    assert promote_success.json()["role"] == "admin"


# ===========================================================================
# Gate 2: Cross-User & Cross-Project Data Isolation
# ===========================================================================
@pytest.mark.asyncio
async def test_gate2_cross_user_project_and_scan_isolation(client: AsyncClient):
    """User B must be completely blocked from accessing User A's projects, scans, and jobs."""
    # Register User A
    await client.post(
        "/auth/register",
        json={
            "username": "usera",
            "email": "a@domain.com",
            "password": "Password1234!",
            "role": "operator",
        },
    )
    res_a = await client.post(
        "/auth/login", data={"username": "usera", "password": "Password1234!"}
    )
    token_a = res_a.json()["access_token"]

    # Register User B
    await client.post(
        "/auth/register",
        json={
            "username": "userb",
            "email": "b@domain.com",
            "password": "Password1234!",
            "role": "operator",
        },
    )
    res_b = await client.post(
        "/auth/login", data={"username": "userb", "password": "Password1234!"}
    )
    token_b = res_b.json()["access_token"]

    # User A creates Project A
    proj_a_res = await client.post(
        "/projects",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Project Alpha", "description": "User A confidential data"},
    )
    assert proj_a_res.status_code == 201
    project_a_id = proj_a_res.json()["id"]

    # User A adds a valid target
    target_res = await client.post(
        f"/projects/{project_a_id}/targets",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"value": "alpha.example.com", "target_type": "subdomain"},
    )
    assert target_res.status_code == 201
    target_id = target_res.json()["id"]

    # User A creates Scan A
    scan_res = await client.post(
        "/scans",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"project_id": project_a_id, "target_ids": [target_id], "profile": "basic"},
    )
    assert scan_res.status_code == 201
    scan_a_id = scan_res.json()["id"]

    # User B attempts to access User A's project -> 403 Forbidden
    cross_proj = await client.get(
        f"/projects/{project_a_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert cross_proj.status_code == 403

    # User B attempts to access User A's scan -> 403 Forbidden
    cross_scan = await client.get(
        f"/scans/{scan_a_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert cross_scan.status_code == 403

    # User B attempts to cancel User A's scan -> 403 Forbidden
    cross_cancel = await client.post(
        f"/scans/{scan_a_id}/cancel",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert cross_cancel.status_code == 403

    # User B listing projects must NOT contain User A's project
    b_projects = await client.get("/projects", headers={"Authorization": f"Bearer {token_b}"})
    assert b_projects.status_code == 200
    assert not any(p["id"] == project_a_id for p in b_projects.json())

    # User B listing scans must NOT contain User A's scan
    b_scans = await client.get("/scans", headers={"Authorization": f"Bearer {token_b}"})
    assert b_scans.status_code == 200
    assert not any(s["id"] == scan_a_id for s in b_scans.json())


@pytest.mark.asyncio
async def test_gate2_cross_user_finding_and_asset_leakage_blocked(client: AsyncClient):
    """User B must not receive User A's findings, assets, or reports."""
    # Seed active users in database
    async with TestSessionLocal() as session:
        user_a = User(
            id="user_a_id",
            username="user_a",
            email="a@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        user_b = User(
            id="user_b_id",
            username="user_b",
            email="b@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        session.add_all([user_a, user_b])
        await session.flush()

        proj_a = Project(id="proj_a_id", name="Project A", owner_id="user_a_id")
        session.add(proj_a)
        await session.flush()

        target_a = Target(
            id="target_a_id", project_id=proj_a.id, target="a.com", target_type="domain"
        )
        session.add(target_a)
        await session.flush()

        scan_a = Scan(
            id="scan_a_id", project_id=proj_a.id, target_id=target_a.id, scan_type="basic"
        )
        session.add(scan_a)
        await session.flush()

        asset_a = Asset(
            id="asset_a_id",
            project_id=proj_a.id,
            asset_type="DOMAIN",
            value="secret.a.com",
            source="subfinder",
        )
        finding_a = Finding(
            id="finding_a_id",
            scan_id=scan_a.id,
            severity=SeverityEnum.critical,
            title="RCE in User A",
            description="Secret vuln",
        )
        session.add_all([asset_a, finding_a])
        await session.commit()

    token_b = create_access_token("user_b_id", role="operator")

    # User B requests /assets -> empty list
    res_assets = await client.get("/assets", headers={"Authorization": f"Bearer {token_b}"})
    assert res_assets.status_code == 200
    assert res_assets.json() == []

    # User B requests /findings -> empty list
    res_findings = await client.get("/findings", headers={"Authorization": f"Bearer {token_b}"})
    assert res_findings.status_code == 200
    assert res_findings.json() == []

    # User B requests /risk -> 0 score and 0 findings
    res_risk = await client.get("/risk", headers={"Authorization": f"Bearer {token_b}"})
    assert res_risk.status_code == 200
    assert res_risk.json()["project_risk_score"] == 0.0
    assert res_risk.json()["total_findings"] == 0

    # User B attempts to access User A's assets by project_id -> 403 Forbidden
    res_proj_assets = await client.get(
        "/assets?project_id=proj_a_id", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res_proj_assets.status_code == 403

    # User B attempts to access User A's findings by project_id -> 403 Forbidden
    res_proj_findings = await client.get(
        "/findings?project_id=proj_a_id", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res_proj_findings.status_code == 403

    # User B attempts to generate report for User A's project -> 403 Forbidden
    res_report = await client.post(
        "/reports/generate?project_id=proj_a_id", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res_report.status_code == 403


# ===========================================================================
# Gate 3: SSRF & Scope Bypass Prevention
# ===========================================================================
def test_gate3_target_normalization_rejects_loopback_and_metadata():
    """Verify loopback, 169.254.169.254, localhost, and 0.0.0.0 are rejected."""
    dangerous_targets = [
        "127.0.0.1",
        "127.0.0.2",
        "127.100.200.1",
        "169.254.169.254",
        "169.254.1.1",
        "0.0.0.0",
        "localhost",
        "http://localhost",
        "http://localhost:8080/admin",
        "http://127.0.0.1:8000/api",
        "http://169.254.169.254/latest/meta-data/",
        "https://169.254.169.254",
    ]
    for target in dangerous_targets:
        with pytest.raises(TargetValidationError) as exc:
            normalize_target(target)
        err_msg = str(exc.value).lower()
        assert "restricted" in err_msg or "valid hostname" in err_msg


def test_gate3_scope_rule_boundary_hardening():
    """Verify hostname suffix and URL path boundaries resist bypasses."""
    # Test Hostname suffix boundary hardening
    host_rules = [
        NormalizedTarget(value="*.example.com", target_type="domain"),
        NormalizedTarget(value="example.com", target_type="domain"),
    ]
    assert scope_allows(NormalizedTarget("sub.example.com", "subdomain"), host_rules, []) is True
    assert scope_allows(NormalizedTarget("api.v1.example.com", "subdomain"), host_rules, []) is True
    assert scope_allows(NormalizedTarget("example.com", "domain"), host_rules, []) is True

    # Suffix spoofing attacks -> MUST BE DENIED
    assert scope_allows(NormalizedTarget("evil-example.com", "domain"), host_rules, []) is False
    assert scope_allows(NormalizedTarget("attacker-example.com", "domain"), host_rules, []) is False
    assert (
        scope_allows(NormalizedTarget("example.com.attacker.com", "subdomain"), host_rules, [])
        is False
    )
    assert (
        scope_allows(NormalizedTarget("example.com.evil.io", "subdomain"), host_rules, []) is False
    )

    # Test URL path boundary hardening (only URL rule present)
    url_rules = [
        NormalizedTarget(value="https://example.com/api", target_type="url"),
    ]
    assert scope_allows(NormalizedTarget("https://example.com/api", "url"), url_rules, []) is True
    assert (
        scope_allows(NormalizedTarget("https://example.com/api/v1/users", "url"), url_rules, [])
        is True
    )

    # URL path prefix spoofing -> MUST BE DENIED
    assert (
        scope_allows(NormalizedTarget("https://example.com/apiscam", "url"), url_rules, []) is False
    )
    assert (
        scope_allows(NormalizedTarget("https://example.com/apihack/token", "url"), url_rules, [])
        is False
    )


def test_gate3_http_client_redirect_ssrf_blocking():
    """Verify HttpClient blocks redirect to internal loopback and metadata addresses."""
    # Test 1: Direct localhost / link-local / loopback blocking
    assert is_private_ip("127.0.0.1") is True
    assert is_private_ip("169.254.169.254") is True

    with pytest.raises(HttpError):
        resolve_and_check_ssrf("http://localhost:8000")

    # Test 2: Redirect evasion -> initial public hop redirects to 127.0.0.1
    mock_session = MagicMock()

    # Hop 1: 302 redirect to http://127.0.0.1:8000
    hop1_resp = MagicMock()
    hop1_resp.status_code = 302
    hop1_resp.headers = {"Location": "http://127.0.0.1:8000/internal-secrets"}

    # Mock Session.get to return hop1_resp
    mock_session.get.return_value = hop1_resp

    with patch("reconx.core.utils.http_client.HttpClient.get_session", return_value=mock_session):
        # We allow hop 1 public resolution
        with patch("reconx.core.utils.http_client.socket.getaddrinfo") as mock_dns:

            def dns_side_effect(host, port):
                if host == "public-site.com":
                    return [(2, 1, 6, "", ("93.184.216.34", 80))]
                elif host in ("127.0.0.1", "localhost"):
                    return [(2, 1, 6, "", ("127.0.0.1", 80))]
                return [(2, 1, 6, "", (host, 80))]

            mock_dns.side_effect = dns_side_effect

            res = HttpClient.get("http://public-site.com/redirect")
            assert res["status_code"] == 0
            assert "SSRF attempt blocked" in res["error"]


# ===========================================================================
# Gate 4: WebSocket Authentication & Stream Authorization
# ===========================================================================
def test_gate4_websocket_unauthenticated_connection_rejected():
    """WebSocket connection without token must be closed with WS 1008 Policy Violation."""
    client = TestClient(redteam_app)
    try:
        with client.websocket_connect("/ws") as ws:
            ws.receive_text()
    except WebSocketDisconnect as exc:
        assert exc.code == 1008


def test_gate4_websocket_invalid_token_rejected():
    """WebSocket connection with invalid token must be closed with WS 1008 Policy Violation."""
    client = TestClient(redteam_app)
    try:
        with client.websocket_connect("/ws?token=invalid_garbage_token") as ws:
            ws.receive_text()
    except WebSocketDisconnect as exc:
        assert exc.code == 1008


def test_gate4_websocket_cross_user_scan_stream_rejected():
    """User B cannot connect to User A's scan stream via WebSocket."""
    token_b = create_access_token("user_b_id", role="operator")
    client = TestClient(redteam_app)
    try:
        with client.websocket_connect(
            f"/ws/scans/non_existent_or_user_a_scan?token={token_b}"
        ) as ws:
            ws.receive_text()
    except WebSocketDisconnect as exc:
        assert exc.code == 1008


def test_gate4_websocket_authenticated_general_stream_accepted():
    """Valid JWT token connects successfully to WebSocket general stream and receives ping/pong."""

    async def seed():
        async with test_engine.begin() as conn:
            await conn.run_sync(BaseModel.metadata.create_all)
        async with TestSessionLocal() as session:
            u = User(
                id="legit_user",
                username="legit_user",
                email="legit@ws.com",
                password_hash="hash",
                role="operator",
                is_active=True,
            )
            session.add(u)
            await session.commit()

    asyncio.run(seed())

    token = create_access_token("legit_user", role="operator")
    client = TestClient(redteam_app)
    with client.websocket_connect(f"/ws?token={token}") as ws:
        ws.send_text("ping")
        resp = ws.receive_text()
        assert resp == "pong"


def test_gate4_real_foreign_scan_and_job_websocket_rejected():
    """User B cannot connect to User A's real, seeded scan or job streams via WebSocket."""

    async def seed():
        async with test_engine.begin() as conn:
            await conn.run_sync(BaseModel.metadata.create_all)
        async with TestSessionLocal() as session:
            u_a = User(
                id="user_a_ws",
                username="user_a_ws",
                email="a@ws.com",
                password_hash="hash",
                role="operator",
                is_active=True,
            )
            u_b = User(
                id="user_b_ws",
                username="user_b_ws",
                email="b@ws.com",
                password_hash="hash",
                role="operator",
                is_active=True,
            )
            session.add_all([u_a, u_b])
            await session.flush()

            proj = Project(id="proj_ws_a", name="Project A", owner_id="user_a_ws")
            session.add(proj)
            await session.flush()

            target = Target(
                id="target_ws_a", project_id=proj.id, target="a.com", target_type="domain"
            )
            session.add(target)
            await session.flush()

            scan = Scan(id="scan_ws_a", project_id=proj.id, target_id=target.id, scan_type="basic")
            session.add(scan)
            await session.flush()

            job = Job(id="job_ws_a", scan_id=scan.id, tool_id="subfinder", status="QUEUED")
            session.add(job)
            await session.commit()

    asyncio.run(seed())

    token_b = create_access_token("user_b_ws", role="operator")
    token_a = create_access_token("user_a_ws", role="operator")
    client = TestClient(redteam_app)

    # User B connecting to User A's real scan -> WS 1008
    try:
        with client.websocket_connect(f"/ws/scans/scan_ws_a?token={token_b}") as ws:
            ws.receive_text()
            pytest.fail("User B connected to User A's scan stream")
    except WebSocketDisconnect as exc:
        assert exc.code == 1008

    # User B connecting to User A's real job -> WS 1008
    try:
        with client.websocket_connect(f"/ws/jobs/job_ws_a?token={token_b}") as ws:
            ws.receive_text()
            pytest.fail("User B connected to User A's job stream")
    except WebSocketDisconnect as exc:
        assert exc.code == 1008

    # User A connects to scan stream -> succeeds
    with client.websocket_connect(f"/ws/scans/scan_ws_a?token={token_a}") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "pong"

    # User A connects to job stream -> succeeds
    with client.websocket_connect(f"/ws/jobs/job_ws_a?token={token_a}") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "pong"


def test_gate4_inactive_user_websocket_rejected():
    """Inactive user token connecting to WebSocket must be closed with WS 1008."""

    async def seed():
        async with TestSessionLocal() as session:
            u = User(
                id="user_disabled",
                username="disabled",
                email="dis@ws.com",
                password_hash="hash",
                role="operator",
                is_active=False,
            )
            session.add(u)
            await session.commit()

    asyncio.run(seed())

    token = create_access_token("user_disabled", role="operator")
    client = TestClient(redteam_app)
    try:
        with client.websocket_connect(f"/ws?token={token}") as ws:
            ws.receive_text()
            pytest.fail("Inactive user connected to WebSocket")
    except WebSocketDisconnect as exc:
        assert exc.code == 1008


# ===========================================================================
# Gate 5: Fallback Transparency
# ===========================================================================
@pytest.mark.asyncio
async def test_gate5_fallback_transparency_on_missing_tools():
    """Tool execution without binary must set execution_mode='fallback' or 'unavailable', never claim native."""
    subfinder = tool_registry.get_adapter("subfinder")
    assert subfinder is not None

    # Patch subfinder as not installed and mock DNS resolution so test runs instantaneously
    with (
        patch("shutil.which", return_value=None),
        patch("socket.gethostbyname", return_value="1.2.3.4"),
    ):
        res = await subfinder.run("example.com")
        # Python DNS fallback returns fallback mode with reduced capability
        assert res.execution_mode == "fallback"
        assert res.capability_level == "reduced"
        assert res.fallback_reason is not None
        assert "fallback" in res.fallback_reason.lower()

    nmap = tool_registry.get_adapter("nmap")
    assert nmap is not None
    # Patch nmap as not installed via shutil.which
    with patch("shutil.which", return_value=None):
        res = await nmap.run("example.com")
        assert res.execution_mode == "unavailable"
        assert res.capability_level == "none"
        assert res.fallback_reason is not None
        assert "missing" in res.fallback_reason.lower()


# ===========================================================================
# Gate 1 Expansion: Advanced JWT & Authentication Attacks
# ===========================================================================
@pytest.mark.asyncio
async def test_gate1_jwt_tampered_signature_rejected(client: AsyncClient):
    """Tampering with signature in JWT token must return 401 Unauthorized."""
    token = create_access_token("valid_user", role="operator")
    parts = token.split(".")
    tampered_sig = parts[2][:-4] + ("AAAA" if parts[2][-4:] != "AAAA" else "BBBB")
    bad_token = f"{parts[0]}.{parts[1]}.{tampered_sig}"

    res = await client.get("/projects", headers={"Authorization": f"Bearer {bad_token}"})
    assert res.status_code == 401
    assert "invalid token" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_gate1_jwt_algorithm_none_rejected(client: AsyncClient):
    """Token with algorithm 'none' must be rejected with 401 Unauthorized."""
    import jwt

    none_token = jwt.encode({"sub": "admin", "role": "admin"}, key="", algorithm="none")
    res = await client.get("/projects", headers={"Authorization": f"Bearer {none_token}"})
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_gate1_jwt_expired_token_rejected(client: AsyncClient):
    """Expired token must return 401 Token is expired."""
    from datetime import datetime, timedelta, timezone

    import jwt

    from reconx.config.settings import settings

    expired_payload = {
        "sub": "user_123",
        "role": "operator",
        "exp": datetime.now(timezone.utc) - timedelta(hours=1),
    }
    expired_token = jwt.encode(expired_payload, settings.security.jwt_secret, algorithm="HS256")
    res = await client.get("/projects", headers={"Authorization": f"Bearer {expired_token}"})
    assert res.status_code == 401
    assert "token is expired" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_gate1_inactive_and_deleted_user_rejected(client: AsyncClient):
    """Inactive user returns 403 Forbidden; non-existent user returns 401."""
    async with TestSessionLocal() as session:
        user_inactive = User(
            id="inactive_user_id",
            username="inactive_user",
            email="inact@test.com",
            password_hash="hash",
            role="operator",
            is_active=False,
        )
        session.add(user_inactive)
        await session.commit()

    inactive_token = create_access_token("inactive_user_id", role="operator")
    res_inact = await client.get("/projects", headers={"Authorization": f"Bearer {inactive_token}"})
    assert res_inact.status_code in (401, 403)
    assert (
        "deactivated" in res_inact.json()["detail"].lower()
        or "inactive" in res_inact.json()["detail"].lower()
    )

    deleted_token = create_access_token("ghost_deleted_user_id", role="operator")
    res_del = await client.get("/projects", headers={"Authorization": f"Bearer {deleted_token}"})
    assert res_del.status_code == 401


@pytest.mark.asyncio
async def test_gate1_viewer_and_operator_cannot_elevate_roles(client: AsyncClient):
    """Viewer and operator users cannot elevate roles via PATCH /users/{id}/role."""
    async with TestSessionLocal() as session:
        u_viewer = User(
            id="u_viewer_id",
            username="viewer_user",
            email="v@test.com",
            password_hash="hash",
            role="viewer",
            is_active=True,
        )
        session.add(u_viewer)
        await session.commit()

    v_token = create_access_token("u_viewer_id", role="viewer")
    for bad_role in ["admin", "superadmin", "ADMIN", "operator"]:
        res = await client.patch(
            "/users/u_viewer_id/role",
            headers={"Authorization": f"Bearer {v_token}"},
            json={"role": bad_role},
        )
        assert res.status_code == 403


# ===========================================================================
# Gate 2 Expansion: Complete Cross-Tenant Mutation Matrix
# ===========================================================================
@pytest.mark.asyncio
async def test_gate2_cross_tenant_mutation_matrix(client: AsyncClient):
    """User B must be rejected with 403 on ALL mutation endpoints for User A's resources."""
    async with TestSessionLocal() as session:
        u_a = User(
            id="user_a_mut",
            username="user_a_mut",
            email="a_mut@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        u_b = User(
            id="user_b_mut",
            username="user_b_mut",
            email="b_mut@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        session.add_all([u_a, u_b])
        await session.flush()

        proj_a = Project(id="proj_a_mut", name="Project A", owner_id="user_a_mut")
        session.add(proj_a)
        await session.flush()

        target_a = Target(
            id="target_a_mut",
            project_id=proj_a.id,
            target="a.com",
            target_type="domain",
            in_scope=True,
        )
        session.add(target_a)
        await session.flush()

        scan_a = Scan(
            id="scan_a_mut",
            project_id=proj_a.id,
            target_id=target_a.id,
            scan_type="basic",
            status="running",
        )
        session.add(scan_a)
        await session.flush()

        job_a = Job(id="job_a_mut", scan_id=scan_a.id, tool_id="subfinder", status="RUNNING")
        asset_a = Asset(
            id="asset_a_mut",
            project_id=proj_a.id,
            asset_type="DOMAIN",
            value="secret.a.com",
            source="subfinder",
        )
        session.add_all([job_a, asset_a])
        await session.commit()

    token_b = create_access_token("user_b_mut", role="operator")
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 1. PATCH /projects/{id}
    res = await client.patch("/projects/proj_a_mut", headers=headers_b, json={"name": "Hacked"})
    assert res.status_code == 403

    # 2. DELETE /projects/{id}
    res = await client.delete("/projects/proj_a_mut", headers=headers_b)
    assert res.status_code == 403

    # 3. POST /projects/{id}/targets
    res = await client.post(
        "/projects/proj_a_mut/targets",
        headers=headers_b,
        json={"value": "b.com", "target_type": "domain"},
    )
    assert res.status_code == 403

    # 4. GET /projects/{id}/targets/{target_id}
    res = await client.get("/projects/proj_a_mut/targets/target_a_mut", headers=headers_b)
    assert res.status_code == 403

    # 5. PATCH /projects/{id}/targets/{target_id}
    res = await client.patch(
        "/projects/proj_a_mut/targets/target_a_mut", headers=headers_b, json={"in_scope": False}
    )
    assert res.status_code == 403

    # 6. DELETE /projects/{id}/targets/{target_id}
    res = await client.delete("/projects/proj_a_mut/targets/target_a_mut", headers=headers_b)
    assert res.status_code == 403

    # 7. POST /scans/{id}/cancel
    res = await client.post("/scans/scan_a_mut/cancel", headers=headers_b)
    assert res.status_code == 403

    # 8. POST /jobs/{id}/cancel
    res = await client.post("/jobs/job_a_mut/cancel", headers=headers_b)
    assert res.status_code == 403

    # 9. GET /assets/{id}/graph
    res = await client.get("/assets/asset_a_mut/graph", headers=headers_b)
    assert res.status_code == 403


# ===========================================================================
# Gate 3 Expansion: Decimal/Hex IPv4, IPv6 & Mixed DNS Rebinding
# ===========================================================================
def test_gate3_decimal_hex_and_ipv6_private_addresses():
    """Verify enhanced is_private_ip catches integer/decimal, hex, and IPv6 variants."""
    assert is_private_ip("2130706433") is True  # decimal for 127.0.0.1
    assert is_private_ip("0x7f000001") is True  # hex for 127.0.0.1
    assert is_private_ip("::1") is True  # IPv6 loopback
    assert is_private_ip("fe80::1") is True  # IPv6 link-local
    assert is_private_ip("fc00::1") is True  # IPv6 unique local
    assert is_private_ip("::ffff:127.0.0.1") is True  # IPv4-mapped IPv6 loopback
    assert is_private_ip("::ffff:10.0.0.1") is True  # IPv4-mapped IPv6 private
    assert is_private_ip("93.184.216.34") is False  # public IPv4
    assert is_private_ip("2606:2800:220:1:248:1893:25c8:1946") is False  # public IPv6


def test_gate3_mixed_dns_answers_rejected():
    """If DNS answer contains both public and private addresses, the request must be rejected."""
    with patch("socket.getaddrinfo") as mock_dns:
        mock_dns.return_value = [
            (2, 1, 6, "", ("93.184.216.34", 80)),
            (2, 1, 6, "", ("127.0.0.1", 80)),
        ]
        with pytest.raises(HttpError) as exc:
            resolve_and_check_ssrf("http://attacker-rebinding.com")
        assert "private ip 127.0.0.1" in str(exc.value).lower()


def test_gate3_dns_pinning_prevents_rebinding():
    """Verify HttpClient pins the resolved IP so that subsequent socket creation cannot be rebound."""
    from reconx.core.utils.http_client import _DNS_PIN_CACHE

    with patch("socket.getaddrinfo") as mock_dns:
        mock_dns.return_value = [(2, 1, 6, "", ("93.184.216.34", 80))]
        pinned = resolve_and_check_ssrf("http://safe-site.com")
        assert pinned == "93.184.216.34"
        assert _DNS_PIN_CACHE.get("safe-site.com") == "93.184.216.34"


# ===========================================================================
# Gate 6: Worker Execution-Boundary Scope Enforcement
# ===========================================================================
@pytest.mark.asyncio
async def test_gate6_worker_execution_boundary_scope_enforcement():
    """Worker independently rejects out-of-scope targets before executing any tool adapter."""
    import reconx.core.jobs.worker as worker_module

    async with TestSessionLocal() as session:
        user = User(
            id="user_scope_worker",
            username="worker_scope_user",
            email="scope@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        session.add(user)
        await session.flush()

        proj = Project(id="proj_scope_worker", name="Scope Enforced Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        # Scope rule: only corp.example.com is in scope
        rule = Target(
            id="rule_1",
            project_id=proj.id,
            target="*.corp.example.com",
            target_type="domain",
            normalized_value="*.corp.example.com",
            is_scope_rule=True,
            in_scope=True,
        )
        session.add(rule)
        await session.flush()

        scan = Scan(
            id="scan_scope_worker",
            project_id=proj.id,
            target_id=rule.id,
            scan_type="basic",
            status="running",
        )
        session.add(scan)
        await session.flush()

        job_db = Job(
            id="job_injected_out_of_scope", scan_id=scan.id, tool_id="subfinder", status="QUEUED"
        )
        session.add(job_db)
        await session.commit()

    queued_job = QueuedJob(
        priority=1,
        id="job_injected_out_of_scope",
        scan_id="scan_scope_worker",
        tool_id="subfinder",
        target="attacker.com",
    )

    worker = worker_module.JobWorker("test-worker-scope")
    with patch.object(tool_registry.get_adapter("subfinder"), "run") as mock_run:
        await worker.process_job(queued_job)
        mock_run.assert_not_called()

    # Job must be marked FAILED with scope violation error
    assert queued_job.status == "FAILED"
    assert queued_job.exit_code == 403
    assert "scope policy violation" in queued_job.error.lower()

    async with TestSessionLocal() as session:
        job_in_db = await session.scalar(select(Job).where(Job.id == "job_injected_out_of_scope"))
        assert job_in_db.status == "FAILED"
        assert job_in_db.exit_code == 403
        assert "scope policy violation" in job_in_db.error.lower()


# ===========================================================================
# Gate 7: Multi-Level Process Descendant Termination Verification
# ===========================================================================
@pytest.mark.asyncio
async def test_gate7_multilevel_process_tree_descendant_termination():
    """ProcessManager must terminate parent, child, and grandchild processes without zombies."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
        pids_file = f.name

    inner_code = (
        "import os, subprocess, sys\n"
        'with open(sys.argv[1], "a") as f: f.write(str(os.getpid()) + chr(10)); f.flush()\n'
        'g = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])\n'
        'with open(sys.argv[1], "a") as f: f.write(str(g.pid) + chr(10)); f.flush()\n'
        "g.wait()\n"
    )
    outer_code = (
        "import os, subprocess, sys\n"
        'with open(sys.argv[1], "a") as f: f.write(str(os.getpid()) + chr(10)); f.flush()\n'
        f'c = subprocess.Popen([sys.executable, "-c", {repr(inner_code)}, sys.argv[1]])\n'
        "c.wait()\n"
    )

    cmd = [sys.executable, "-c", outer_code, pids_file]
    res = await ProcessManager.run_command(cmd, timeout=0.8)
    assert res.timed_out is True

    with open(pids_file) as f:
        lines = [int(line.strip()) for line in f if line.strip().isdigit()]
    os.unlink(pids_file)

    assert len(lines) == 3 and len(set(lines)) == 3, f"Expected 3 distinct PIDs, got {lines}"
    for pid in lines:
        alive = True
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            alive = False
        assert not alive, f"Descendant PID {pid} was not terminated!"


# ===========================================================================
# Gate 8: Worker Crash Recovery for Stuck Jobs
# ===========================================================================
@pytest.mark.asyncio
async def test_gate8_worker_crash_recovery_stuck_jobs():
    """Worker startup must detect and recover jobs and scans left in RUNNING due to a crash."""
    import reconx.core.jobs.worker as worker_module

    async with TestSessionLocal() as session:
        user = User(
            id="user_crash_rec",
            username="crash_user",
            email="crash@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        session.add(user)
        await session.flush()

        proj = Project(id="proj_crash_rec", name="Crash Recovery Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        target = Target(
            id="target_crashed", project_id=proj.id, target="example.com", target_type="domain"
        )
        session.add(target)
        await session.flush()

        scan = Scan(
            id="scan_crashed",
            project_id=proj.id,
            target_id=target.id,
            scan_type="basic",
            status="running",
        )
        session.add(scan)
        await session.flush()

        stuck_job = Job(id="job_crashed", scan_id=scan.id, tool_id="subfinder", status="RUNNING")
        session.add(stuck_job)
        await session.commit()

    worker = worker_module.JobWorker("crash-recovery-worker")
    await worker.recover_stuck_jobs()

    async with TestSessionLocal() as session:
        recovered_job = await session.scalar(select(Job).where(Job.id == "job_crashed"))
        assert recovered_job.status == "FAILED"
        assert "worker crash recovery" in recovered_job.error.lower()

        recovered_scan = await session.scalar(select(Scan).where(Scan.id == "scan_crashed"))
        assert recovered_scan.status == "failed"


# ===========================================================================
# Gate 9: Job Queue Deduplication & Idempotency
# ===========================================================================
@pytest.mark.asyncio
async def test_gate9_job_queue_deduplication():
    """Enqueueing an active job ID twice must be deduplicated and not produce duplicate executions."""
    from reconx.core.jobs.queue import JobQueue

    test_queue = JobQueue()
    j1 = await test_queue.enqueue("subfinder", "example.com", "scan_dedup", job_id="fixed_dedup_1")
    assert j1.id == "fixed_dedup_1"
    assert test_queue._queue.qsize() == 1

    # Attempt second enqueue with same job_id while active
    j2 = await test_queue.enqueue("subfinder", "example.com", "scan_dedup", job_id="fixed_dedup_1")
    assert j2.id == "fixed_dedup_1"
    # Queue size must remain 1
    assert test_queue._queue.qsize() == 1


# ===========================================================================
# Gate 10: Fallback Transparency in Report Builder
# ===========================================================================
@pytest.mark.asyncio
async def test_gate10_fallback_transparency_in_report_builder():
    """Reports must explicitly disclose when tools executed in fallback mode with reduced capabilities."""
    from reconx.reporting.report_builder import ReportBuilder

    async with TestSessionLocal() as session:
        user = User(
            id="user_rep_fb",
            username="rep_fb_user",
            email="fb@rep.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        session.add(user)
        await session.flush()

        proj = Project(id="proj_rep_fb", name="Fallback Report Project", owner_id=user.id)
        session.add(proj)
        await session.flush()

        target = Target(
            id="target_rep_fb", project_id=proj.id, target="example.com", target_type="domain"
        )
        session.add(target)
        await session.flush()

        scan = Scan(
            id="scan_rep_fb",
            project_id=proj.id,
            target_id=target.id,
            scan_type="basic",
            status="completed",
        )
        session.add(scan)
        await session.flush()

        job_fb = Job(
            id="job_rep_fb",
            scan_id=scan.id,
            tool_id="subfinder",
            status="COMPLETED",
            execution_mode="fallback",
            capability_level="reduced",
            fallback_reason="Subfinder binary not installed, used Python DNS fallback",
        )
        session.add(job_fb)
        await session.commit()

        builder = ReportBuilder(session)
        data = await builder.build_executive_data(project_ids=[proj.id])
        assert "tool_disclosures" in data
        assert len(data["tool_disclosures"]) > 0
        disclosure = data["tool_disclosures"][0]
        assert "subfinder" in disclosure
        assert "FALLBACK" in disclosure
        assert "REDUCED" in disclosure
        assert "Python DNS fallback" in disclosure
        assert "Tool Execution Disclosures" in data["executive_summary"]


# ===========================================================================
# Gate 11: Concurrent Scans & Multi-Tenant Concurrency Verification
# ===========================================================================
@pytest.mark.asyncio
async def test_gate11_concurrent_scans_multi_tenant_isolation(client: AsyncClient):
    """Multiple concurrent scans across different tenants must maintain strict isolation."""
    # Register Alice & Bob
    await client.post(
        "/auth/register",
        json={
            "username": "alice_conc",
            "email": "a@conc.com",
            "password": "Password123!",
            "role": "operator",
        },
    )
    await client.post(
        "/auth/register",
        json={
            "username": "bob_conc",
            "email": "b@conc.com",
            "password": "Password123!",
            "role": "operator",
        },
    )

    res_a = await client.post(
        "/auth/login", data={"username": "alice_conc", "password": "Password123!"}
    )
    res_b = await client.post(
        "/auth/login", data={"username": "bob_conc", "password": "Password123!"}
    )
    tok_a = res_a.json()["access_token"]
    tok_b = res_b.json()["access_token"]

    h_a = {"Authorization": f"Bearer {tok_a}"}
    h_b = {"Authorization": f"Bearer {tok_b}"}

    # Alice creates 2 projects; Bob creates 1 project
    p1 = (await client.post("/projects", headers=h_a, json={"name": "Alice P1"})).json()["id"]
    p2 = (await client.post("/projects", headers=h_a, json={"name": "Alice P2"})).json()["id"]
    p3 = (await client.post("/projects", headers=h_b, json={"name": "Bob P1"})).json()["id"]

    t1 = (
        await client.post(
            f"/projects/{p1}/targets",
            headers=h_a,
            json={"value": "a1.example.com", "target_type": "subdomain"},
        )
    ).json()["id"]
    t2 = (
        await client.post(
            f"/projects/{p2}/targets",
            headers=h_a,
            json={"value": "a2.example.com", "target_type": "subdomain"},
        )
    ).json()["id"]
    t3 = (
        await client.post(
            f"/projects/{p3}/targets",
            headers=h_b,
            json={"value": "b1.example.com", "target_type": "subdomain"},
        )
    ).json()["id"]

    # Concurrently launch 3 scans
    scans = await asyncio.gather(
        client.post(
            "/scans", headers=h_a, json={"project_id": p1, "target_ids": [t1], "profile": "basic"}
        ),
        client.post(
            "/scans", headers=h_a, json={"project_id": p2, "target_ids": [t2], "profile": "basic"}
        ),
        client.post(
            "/scans", headers=h_b, json={"project_id": p3, "target_ids": [t3], "profile": "basic"}
        ),
    )
    for s in scans:
        assert s.status_code == 201

    # Verify Alice cannot see Bob's scans or project
    alice_projects = (await client.get("/projects", headers=h_a)).json()
    assert len(alice_projects) == 2
    assert not any(p["id"] == p3 for p in alice_projects)

    bob_projects = (await client.get("/projects", headers=h_b)).json()
    assert len(bob_projects) == 1
    assert bob_projects[0]["id"] == p3


# ===========================================================================
# Phase 5: DNS Pinning Task-Isolation & Cleanup Verification
# ===========================================================================
@pytest.mark.asyncio
async def test_gate3_dns_pinning_task_isolation_and_cleanup():
    """DNS pin cache must be isolated per asyncio task and cleaned up after execution."""
    from reconx.core.utils.http_client import (
        clear_dns_pins,
        get_dns_pins,
        set_dns_pin,
    )

    clear_dns_pins()
    assert get_dns_pins() == {}

    async def task_a():
        set_dns_pin("example.com", "93.184.216.34")
        await asyncio.sleep(0.05)
        pins = get_dns_pins()
        assert pins.get("example.com") == "93.184.216.34"

    async def task_b():
        set_dns_pin("example.com", "198.51.100.1")
        await asyncio.sleep(0.05)
        pins = get_dns_pins()
        assert pins.get("example.com") == "198.51.100.1"

    await asyncio.gather(task_a(), task_b())

    # After execution, pins must not leak into parent task
    assert get_dns_pins() == {}


# ===========================================================================
# Phase 5: Multi-Hop SSRF Redirect-Chain Hardening
# ===========================================================================
def test_gate3_multi_hop_redirect_chain_ssrf():
    """HttpClient must block redirect chains terminating in private, IPv6, or obfuscated addresses."""

    # 1. Multi-hop redirect terminating in 127.0.0.1
    class MockResp:
        def __init__(self, status_code, location=None):
            self.status_code = status_code
            self.headers = {"Location": location} if location else {}
            self.text = "ok"

    mock_session = MagicMock()
    with patch.object(HttpClient, "get_session", return_value=mock_session):
        with patch("reconx.core.utils.http_client.socket.getaddrinfo") as mock_dns:

            def dns_side_effect(host, port=None):
                if host == "allowed.example.com":
                    return [(2, 1, 6, "", ("93.184.216.34", 80))]
                return [(2, 1, 6, "", (host, 80))]

            mock_dns.side_effect = dns_side_effect

            # Chain: hop1 -> hop2 -> 127.0.0.1
            mock_session.get.side_effect = [
                MockResp(302, "http://allowed.example.com/hop2"),
                MockResp(302, "http://127.0.0.1/admin"),
            ]
            res = HttpClient.get("http://allowed.example.com/hop1")
            assert res["status_code"] == 0
            assert "ssrf attempt blocked" in res["error"].lower()

            # 2. Multi-hop redirect terminating in IPv6 loopback [::1]
            mock_session.get.side_effect = [
                MockResp(302, "http://allowed.example.com/hop2"),
                MockResp(302, "http://[::1]/secret"),
            ]
            res = HttpClient.get("http://allowed.example.com/hop1")
            assert res["status_code"] == 0
            assert "ssrf attempt blocked" in res["error"].lower()

            # 3. Multi-hop redirect terminating in decimal IP 2130706433 (127.0.0.1)
            mock_session.get.side_effect = [
                MockResp(302, "http://allowed.example.com/hop2"),
                MockResp(302, "http://2130706433/"),
            ]
            res = HttpClient.get("http://allowed.example.com/hop1")
            assert res["status_code"] == 0
            assert "ssrf attempt blocked" in res["error"].lower()

            # 4. Multi-hop redirect terminating in hex IP 0x7f000001 (127.0.0.1)
            mock_session.get.side_effect = [
                MockResp(302, "http://allowed.example.com/hop2"),
                MockResp(302, "http://0x7f000001/"),
            ]
            res = HttpClient.get("http://allowed.example.com/hop1")
            assert res["status_code"] == 0
            assert "ssrf attempt blocked" in res["error"].lower()

            # 5. Infinite redirect loop exceeding max_redirects
            mock_session.get.side_effect = [MockResp(302, "http://allowed.example.com/loop")] * 10
            res = HttpClient.get("http://allowed.example.com/loop", timeout=(1, 2))
            assert res["status_code"] == 0
            assert "too many redirects" in res["error"].lower()


# ===========================================================================
# Phase 5: Universal Tool Execution Scope Enforcement
# ===========================================================================
@pytest.mark.asyncio
async def test_gate6_universal_tool_execution_scope_enforcement(client: AsyncClient):
    """Every manual tool, CLI quick scan, and workflow path must enforce scope boundaries."""
    from reconx.cli.scan import quick_scan
    from reconx.core.workflow.exceptions import WorkflowValidationError
    from reconx.core.workflow.workflow_engine import WorkflowEngine

    # Register operator
    await client.post(
        "/auth/register",
        json={
            "username": "op_scope_all",
            "email": "scope_all@test.com",
            "password": "Password123!",
            "role": "operator",
        },
    )
    login_res = await client.post(
        "/auth/login", data={"username": "op_scope_all", "password": "Password123!"}
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Manual API run against loopback -> 400 Bad Request
    res = await client.post("/tools/subfinder/run", headers=headers, json={"target": "127.0.0.1"})
    assert res.status_code == 400
    assert "restricted" in res.json()["detail"].lower()

    # 2. Manual API run against cloud metadata -> 400 Bad Request
    res = await client.post(
        "/tools/subfinder/run",
        headers=headers,
        json={"target": "http://169.254.169.254/latest/meta-data/"},
    )
    assert res.status_code == 400
    assert "restricted" in res.json()["detail"].lower()

    # 3. Manual API run against IPv6 loopback -> 400 Bad Request
    res = await client.post(
        "/tools/subfinder/run", headers=headers, json={"target": "http://[::1]/"}
    )
    assert res.status_code == 400
    assert "restricted" in res.json()["detail"].lower()

    # 4. Manual API run with project_id enforcing project scope
    proj_res = await client.post(
        "/projects", headers=headers, json={"name": "Scope Restricted Proj"}
    )
    assert proj_res.status_code == 201
    proj_id = proj_res.json()["id"]

    # Scope rule: only *.example.com is in scope
    await client.post(
        f"/projects/{proj_id}/targets",
        headers=headers,
        json={
            "value": "*.example.com",
            "target_type": "domain",
            "is_scope_rule": True,
            "in_scope": True,
        },
    )

    # Out of scope target -> 403 Forbidden
    res = await client.post(
        "/tools/subfinder/run",
        headers=headers,
        json={"target": "attacker.com", "project_id": proj_id},
    )
    assert res.status_code == 403
    assert "outside project scope" in res.json()["detail"].lower()

    # 5. CLI quick_scan rejects restricted target
    with patch.object(tool_registry.get_adapter("httpx"), "run") as mock_run:
        quick_scan("127.0.0.1")
        mock_run.assert_not_called()

    # 6. WorkflowEngine rejects restricted target
    engine = WorkflowEngine()
    with pytest.raises(WorkflowValidationError, match="restricted"):
        await engine.execute_workflow("golden_workflow", "127.0.0.1")


# ===========================================================================
# Phase 5: Database-Level Multi-Worker Atomic Claim & Race Verification
# ===========================================================================
@pytest.mark.asyncio
async def test_gate9_multi_worker_atomic_claim_race():
    """Concurrent workers claiming the same queued job must be atomically deduplicated in DB."""
    import reconx.core.jobs.worker as worker_module

    async with TestSessionLocal() as session:
        user = User(
            id="user_claim_race",
            username="claim_race_user",
            email="race@test.com",
            password_hash="hash",
            role="operator",
            is_active=True,
        )
        session.add(user)
        await session.flush()

        proj = Project(id="proj_claim_race", name="Claim Race Proj", owner_id=user.id)
        session.add(proj)
        await session.flush()

        target = Target(
            id="target_claim_race", project_id=proj.id, target="example.com", target_type="domain"
        )
        session.add(target)
        await session.flush()

        scan = Scan(
            id="scan_claim_race",
            project_id=proj.id,
            target_id=target.id,
            scan_type="basic",
            status="running",
        )
        session.add(scan)
        await session.flush()

        job = Job(id="job_claim_race_1", scan_id=scan.id, tool_id="subfinder", status="QUEUED")
        session.add(job)
        await session.commit()

    worker_1 = worker_module.JobWorker("worker-alpha")
    worker_2 = worker_module.JobWorker("worker-beta")

    # Both workers attempt to atomically claim the exact same job concurrently
    claims = await asyncio.gather(
        worker_1._atomic_claim_job("job_claim_race_1"),
        worker_2._atomic_claim_job("job_claim_race_1"),
    )

    # Exactly ONE worker must succeed (True) and the other must fail (False)
    assert claims.count(True) == 1, f"Expected exactly 1 successful claim, got {claims}"
    assert claims.count(False) == 1, f"Expected exactly 1 failed claim, got {claims}"

    # Database state must be RUNNING with started_at set
    async with TestSessionLocal() as session:
        claimed_job = await session.scalar(select(Job).where(Job.id == "job_claim_race_1"))
        assert claimed_job.status == "RUNNING"
        assert claimed_job.started_at is not None

    # Third claim attempt must also fail
    worker_3 = worker_module.JobWorker("worker-gamma")
    claim_3 = await worker_3._atomic_claim_job("job_claim_race_1")
    assert claim_3 is False


# ===========================================================================
# Phase 5: Process Daemonization & setsid() Escape Boundary Testing
# ===========================================================================
@pytest.mark.asyncio
async def test_gate7_process_daemonization_and_setsid_boundary():
    """Verify ProcessManager handles process session detachment (setsid) without hanging."""
    import sys
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as f:
        log_file = f.name

    # Rogue child attempts setsid() to create its own session group
    script = (
        "import os, sys, time\n"
        "try:\n"
        "    os.setsid()\n"
        "except Exception:\n"
        "    pass\n"
        'with open(sys.argv[1], "w") as f:\n'
        "    f.write(str(os.getpid()))\n"
        "time.sleep(60)\n"
    )

    cmd = [sys.executable, "-c", script, log_file]
    # Timeout after 0.5s: process group kill must fire without hanging event loop
    res = await ProcessManager.run_command(cmd, timeout=0.5)
    assert res.timed_out is True

    # Read child pid
    child_pid = None
    if os.path.exists(log_file):
        with open(log_file) as f:
            content = f.read().strip()
            if content.isdigit():
                child_pid = int(content)
        os.unlink(log_file)

    if child_pid:
        try:
            import signal

            os.kill(child_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
