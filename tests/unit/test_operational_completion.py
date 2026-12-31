import uuid
import pytest
import pytest_asyncio
from pathlib import Path
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.api.main import app
from reconx.core.database.models import BaseModel, Project, Target
from reconx.core.database.session import get_db
from reconx.core.tools.registry import tool_registry


@pytest_asyncio.fixture
async def op_test_db(tmp_path):
    db_file = tmp_path / f"test_op_{uuid.uuid4().hex[:8]}.db"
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


async def _create_user_and_login(ac: AsyncClient, role: str = "operator") -> tuple[str, str, str]:
    uname = f"user_{uuid.uuid4().hex[:6]}"
    pwd = "SecurePassword123!"
    reg = await ac.post(
        "/api/v1/auth/register",
        json={"username": uname, "email": f"{uname}@example.com", "password": pwd, "role": role},
    )
    user_id = reg.json()["id"]
    login = await ac.post("/api/v1/auth/login", data={"username": uname, "password": pwd})
    token = login.json()["access_token"]
    return uname, user_id, token


def test_tool_catalog_source_of_truth():
    """Verify that tool_registry catalog provides single source of truth for all 23 tools."""
    catalog = tool_registry.list_tools(include_previews=True)
    assert len(catalog) == 23, f"Expected 23 tools in catalog, got {len(catalog)}"

    registered = [t for t in catalog if t["adapter_registered"]]
    previews = [t for t in catalog if not t["adapter_registered"]]

    assert len(registered) == 10, f"Expected 10 registered adapters, got {len(registered)}"
    assert len(previews) == 13, f"Expected 13 preview tools, got {len(previews)}"

    reg_ids = {t["id"] for t in registered}
    assert reg_ids == {
        "subfinder",
        "dnsx",
        "httpx",
        "nmap",
        "gobuster",
        "nuclei",
        "katana",
        "ffuf",
        "gau",
        "naabu",
    }

    for t in registered:
        assert t["integration_level"] == "level_5_adapter"
        assert t["execution_capability"] == "executable"
        assert "required_arguments" in t
        assert "scope_requirements" in t
        assert "output_type" in t

    for t in previews:
        assert t["integration_level"] == "level_1_preview"
        assert t["execution_capability"] == "preview"
        assert t["status"] in ("INSTALLED", "MISSING")


@pytest.mark.asyncio
async def test_authenticated_tool_execution(op_test_db):
    """Verify that an authenticated user can execute a registered Level 5 tool."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        _, _, token = await _create_user_and_login(ac)
        headers = {"Authorization": f"Bearer {token}"}

        resp = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers=headers,
            json={"target": "example.com"},
        )
        assert resp.status_code == 200, f"Tool run failed: {resp.text}"
        data = resp.json()
        assert data["tool_id"] == "dnsx"
        assert data["target"] == "example.com"
        assert "job_id" in data
        assert "exit_code" in data
        assert "duration_seconds" in data
        assert "assets" in data


@pytest.mark.asyncio
async def test_unauthenticated_tool_rejection(op_test_db, monkeypatch):
    """Verify opt-in token enforcement rejects unauthenticated tool execution with 401 when RECONX_DEV_AUTO_LOGIN=false."""
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/api/v1/tools/dnsx/run",
            json={"target": "example.com"},
        )
        assert resp.status_code == 401


@pytest.mark.asyncio
async def test_scope_rejection_out_of_scope_target(op_test_db):
    """Verify that targets outside configured project scope rules are rejected with 403."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        _, uid, token = await _create_user_and_login(ac)
        headers = {"Authorization": f"Bearer {token}"}

        # Create project with scope rule only for lab.internal.corp
        pid = f"prj_{uuid.uuid4().hex[:10]}"
        async with op_test_db() as session:
            p = Project(id=pid, name="Scoped Lab", slug=f"lab-{uuid.uuid4().hex[:4]}", owner_id=uid)
            t_rule = Target(
                id=f"tgt_{uuid.uuid4().hex[:8]}",
                project_id=pid,
                target="lab.internal.corp",
                normalized_value="lab.internal.corp",
                target_type="domain",
                is_scope_rule=True,
                in_scope=True,
            )
            session.add_all([p, t_rule])
            await session.commit()

        # Run against out-of-scope target
        resp = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers=headers,
            json={"target": "unauthorized-target.com", "project_id": pid},
        )
        assert resp.status_code == 403
        assert "outside project scope boundary" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_authorized_internal_lab_execution(op_test_db):
    """Verify that explicitly authorized internal lab targets (RFC 1918) are permitted."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        _, uid, token = await _create_user_and_login(ac)
        headers = {"Authorization": f"Bearer {token}"}

        # Create project with scope rule authorizing internal IP range 192.168.50.0/24
        pid = f"prj_{uuid.uuid4().hex[:10]}"
        async with op_test_db() as session:
            p = Project(id=pid, name="Internal PenTest Lab", slug=f"internal-{uuid.uuid4().hex[:4]}", owner_id=uid)
            t_rule = Target(
                id=f"tgt_{uuid.uuid4().hex[:8]}",
                project_id=pid,
                target="192.168.50.0/24",
                normalized_value="192.168.50.0/24",
                target_type="cidr",
                is_scope_rule=True,
                in_scope=True,
            )
            session.add_all([p, t_rule])
            await session.commit()

        # Target 192.168.50.10 is inside authorized lab range
        resp = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers=headers,
            json={"target": "192.168.50.10", "project_id": pid},
        )
        # Should be permitted and executed (not rejected by private IP gate)
        assert resp.status_code == 200


@pytest.mark.asyncio
async def test_loopback_and_metadata_never_allowed(op_test_db):
    """Verify that loopback and cloud metadata are strictly blocked even if scope rule exists."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        _, uid, token = await _create_user_and_login(ac)
        headers = {"Authorization": f"Bearer {token}"}

        # Test loopback
        resp_lb = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers=headers,
            json={"target": "127.0.0.1"},
        )
        assert resp_lb.status_code == 400
        assert "restricted" in resp_lb.json()["detail"].lower()

        # Test IPv6 loopback
        resp_v6 = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers=headers,
            json={"target": "::1"},
        )
        assert resp_v6.status_code == 400

        # Test cloud metadata
        resp_meta = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers=headers,
            json={"target": "169.254.169.254"},
        )
        assert resp_meta.status_code == 400


@pytest.mark.asyncio
async def test_invalid_and_preview_tool_rejection(op_test_db):
    """Verify that invalid tools return 404 and preview tools return informative 400."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        _, _, token = await _create_user_and_login(ac)
        headers = {"Authorization": f"Bearer {token}"}

        # Non-existent tool -> 404
        resp_notfound = await ac.post(
            "/api/v1/tools/unknown_tool_xyz/run",
            headers=headers,
            json={"target": "example.com"},
        )
        assert resp_notfound.status_code == 404

        # Preview tool (e.g. amass) -> 400 with Level 1 preview message
        resp_preview = await ac.post(
            "/api/v1/tools/amass/run",
            headers=headers,
            json={"target": "example.com"},
        )
        assert resp_preview.status_code == 400
        assert "level 1 roadmap preview" in resp_preview.json()["detail"].lower()


@pytest.mark.asyncio
async def test_project_isolation_multi_user(op_test_db):
    """Verify that User A cannot run tools in User B's project, and auto-fallback stays isolated."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        _, uid_a, token_a = await _create_user_and_login(ac)
        _, uid_b, token_b = await _create_user_and_login(ac)

        # Create Project owned by User B
        pid_b = f"prj_{uuid.uuid4().hex[:10]}"
        async with op_test_db() as session:
            pb = Project(id=pid_b, name="User B Private Project", slug=f"proj-b-{uuid.uuid4().hex[:4]}", owner_id=uid_b)
            session.add(pb)
            await session.commit()

        # User A tries to execute inside User B's project -> 403 Forbidden
        resp_cross = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"target": "example.com", "project_id": pid_b},
        )
        assert resp_cross.status_code == 403
        assert "access to project denied" in resp_cross.json()["detail"].lower()

        # User A executes without project_id -> auto-creates or binds to User A's project
        resp_auto = await ac.post(
            "/api/v1/tools/dnsx/run",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"target": "example.com"},
        )
        assert resp_auto.status_code == 200


def test_js_engines_dom_security_patterns():
    """Verify that all 4 recovered JS engines define safeUrl and do not use inline JSON attributes."""
    static_js = Path(__file__).resolve().parent.parent.parent / "src" / "reconx" / "dashboard" / "static" / "js"
    for fname in ["git.js", "graphql.js", "jsanalysis.js", "apidiscovery.js"]:
        fpath = static_js / fname
        code = fpath.read_text(encoding="utf-8")
        assert "function safeUrl(" in code, f"{fname} must define safeUrl"
        assert "recordsMap" in code, f"{fname} must use recordsMap for DOM lookups"
        # Check that inline JSON stringification was replaced
        assert "JSON.stringify(repo)" not in code, f"{fname} should not have JSON.stringify in HTML attributes"
        assert "JSON.stringify(ep)" not in code, f"{fname} should not have JSON.stringify in HTML attributes"


def test_dashboard_v2_streaming_and_data_loaders():
    """Verify that reconx-dashboard-v2.html contains WebSocket streaming and data synchronization."""
    dashboard_path = Path(__file__).resolve().parent.parent.parent / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    code = dashboard_path.read_text(encoding="utf-8")
    assert "connectTerminalWebSocket" in code
    assert "handleLiveSocketEvent" in code
    assert "loadBackendData" in code
    assert "No vulnerabilities or security findings recorded yet" in code
    assert "No previous scans found" in code
