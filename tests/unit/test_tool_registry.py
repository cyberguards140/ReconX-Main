from reconx.core.tools.registry import tool_registry


def test_tool_registry_default_tools():
    tools = tool_registry.list_tools()
    tool_ids = {t["id"] for t in tools}
    assert "subfinder" in tool_ids
    assert "dnsx" in tool_ids
    assert "httpx" in tool_ids
    assert "nmap" in tool_ids
    assert "gobuster" in tool_ids
    assert "nuclei" in tool_ids
    assert "katana" in tool_ids


def test_tool_registry_installed_status():
    from unittest.mock import patch

    nmap = tool_registry.get_adapter("nmap")
    assert nmap is not None

    with patch("reconx.core.tools.base.shutil.which", return_value="/usr/bin/nmap"):
        with patch.object(nmap, "_detect_version", return_value="7.94"):
            installed, path, ver = nmap.refresh_installation_status()
            assert installed is True
            assert path == "/usr/bin/nmap"
            assert ver == "7.94"
            assert nmap.metadata.installed is True
            assert nmap.metadata.executable_path == "/usr/bin/nmap"

    with patch("reconx.core.tools.base.shutil.which", return_value=None):
        installed, path, ver = nmap.refresh_installation_status()
        assert installed is False
        assert path is None
        assert ver is None
        assert nmap.metadata.installed is False

    # Restore host state
    nmap.refresh_installation_status()


def test_nmap_normalization():
    adapter = tool_registry.get_adapter("nmap")
    raw = """
Starting Nmap 7.94 ( https://nmap.org )
Nmap scan report for example.com (93.184.216.34)
PORT    STATE SERVICE VERSION
80/tcp  open  http    Apache httpd 2.4.41
443/tcp open  ssl/http nginx 1.18.0
    """
    assets = adapter.normalize_assets(raw, "example.com")
    findings = adapter.normalize_findings(raw, "example.com")

    asset_vals = [a["value"] for a in assets]
    assert "example.com:80/tcp" in asset_vals
    assert "example.com:443/tcp" in asset_vals
    assert len(findings) == 2


def test_httpx_normalization():
    adapter = tool_registry.get_adapter("httpx")
    raw = (
        '{"url":"https://api.example.com","status_code":200,'
        '"title":"API Portal","tech":["FastAPI","Nginx"]}'
    )
    assets = adapter.normalize_assets(raw, "example.com")
    asset_vals = [a["value"] for a in assets]
    assert "https://api.example.com" in asset_vals
    assert "FastAPI on https://api.example.com" in asset_vals


def test_tool_capability_matrix_schema():
    matrix = tool_registry.get_capability_matrix()
    assert "subfinder" in matrix
    assert "nmap" in matrix
    for info in matrix.values():
        assert "tool" in info
        assert "installed" in info
        assert "native" in info
        assert "fallback" in info
        assert "capability" in info
        assert "active_mode" in info
        assert "last_verified" in info
        assert info["active_mode"] in ("native", "fallback", "unavailable")
        assert info["capability"] in ("full", "reduced", "none")
