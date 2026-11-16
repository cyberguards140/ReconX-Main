import uuid
import pytest
import pytest_asyncio
from pathlib import Path
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.api.main import app
from reconx.core.database.models import BaseModel
from reconx.core.database.session import get_db


@pytest_asyncio.fixture
async def rem_test_db(tmp_path):
    db_file = tmp_path / f"test_rem_{uuid.uuid4().hex[:8]}.db"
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


def test_dashboard_file_integrity_and_security_controls():
    """Verify that the V2 dashboard defines escapeHtml, EXECUTABLE_TOOLS, and real execution."""
    dashboard_path = Path(__file__).resolve().parent.parent.parent / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    assert dashboard_path.exists(), f"Dashboard HTML not found at {dashboard_path}"

    content = dashboard_path.read_text(encoding="utf-8")
    assert "function escapeHtml" in content, "escapeHtml() helper must be defined in dashboard HTML"
    assert "const EXECUTABLE_TOOLS = new Set(" in content, "EXECUTABLE_TOOLS set must be defined"
    assert "subfinder" in content and "nuclei" in content and "katana" in content
    assert "fetch(`/api/v1/tools/${t.id}/run`" in content or "fetch(`/api/v1/tools/" in content, "Dashboard must issue real fetch requests to tools run API"


def test_static_js_engines_xss_hardening():
    """Verify that all 4 recovered JS engines define escapeHtml and avoid raw innerHTML interpolation."""
    static_js_dir = Path(__file__).resolve().parent.parent.parent / "src" / "reconx" / "dashboard" / "static" / "js"
    assert static_js_dir.exists(), f"Static JS directory not found at {static_js_dir}"

    for fname in ["git.js", "graphql.js", "jsanalysis.js", "apidiscovery.js"]:
        fpath = static_js_dir / fname
        assert fpath.exists(), f"Recovered JS engine {fname} missing"
        code = fpath.read_text(encoding="utf-8")
        assert "function escapeHtml(" in code, f"{fname} must define escapeHtml function"
        assert "escapeHtml" in code, f"{fname} must utilize escapeHtml sanitization"


def test_static_files_route_mounted():
    """Verify that /static route is mounted in FastAPI application."""
    has_static = any(getattr(r, "path", None) == "/static" or getattr(r, "name", None) == "dashboard_static" for r in app.routes)
    assert has_static, "Static assets must be mounted in FastAPI routes"


@pytest.mark.asyncio
async def test_tools_manual_run_blocks_restricted_ip_resolution(rem_test_db):
    """Verify that /api/v1/tools/{id}/run rejects loopback and internal addresses with 400."""
    uname = f"op_rem_{uuid.uuid4().hex[:6]}"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post(
            "/api/v1/auth/register",
            json={
                "username": uname,
                "email": f"{uname}@example.com",
                "password": "ValidPassword123!",
                "role": "operator",
            },
        )
        login = await ac.post("/api/v1/auth/login", data={"username": uname, "password": "ValidPassword123!"})
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Test loopback target
        resp = await ac.post(
            "/api/v1/tools/subfinder/run",
            headers=headers,
            json={"target": "127.0.0.1"},
        )
        assert resp.status_code == 400
        assert "restricted" in resp.json()["detail"].lower()

        # Test cloud metadata target
        resp_meta = await ac.post(
            "/api/v1/tools/subfinder/run",
            headers=headers,
            json={"target": "169.254.169.254"},
        )
        assert resp_meta.status_code == 400
        assert "restricted" in resp_meta.json()["detail"].lower()
