"""Comprehensive Automated Test Suite for ReconX Unified CLI.

Verifies command invocation, argument validation, output structure, and error handling
across all reconnaissance, enumeration, intelligence, and configuration command groups.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typer.testing import CliRunner

from reconx.cli.main import app

runner = CliRunner()


def test_cli_version_and_help():
    """Verify top-level version flag and help output."""
    v_res = runner.invoke(app, ["--version"])
    assert v_res.exit_code == 0
    assert "3.0.0" in v_res.output

    h_res = runner.invoke(app, ["--help"])
    assert h_res.exit_code == 0
    assert "config" in h_res.output
    assert "recon" in h_res.output
    assert "enum" in h_res.output
    assert "web" in h_res.output
    assert "crawl" in h_res.output
    assert "js" in h_res.output
    assert "fuzz" in h_res.output
    assert "intel" in h_res.output
    assert "history" in h_res.output
    assert "evidence" in h_res.output
    assert "report" in h_res.output
    assert "workflow" in h_res.output
    assert "dashboard" in h_res.output


def test_cli_config_commands():
    """Verify configuration show, validate, path, and profiles."""
    p_res = runner.invoke(app, ["config", "path"])
    assert p_res.exit_code == 0
    assert "config" in p_res.output

    v_res = runner.invoke(app, ["config", "validate"])
    assert v_res.exit_code == 0
    assert "valid" in v_res.output.lower()

    s_res = runner.invoke(app, ["config", "show"])
    assert s_res.exit_code == 0

    prof_res = runner.invoke(app, ["config", "show", "--profile", "passive"])
    assert prof_res.exit_code == 0


def test_cli_project_commands():
    """Verify project list, create, and show."""
    c_res = runner.invoke(app, ["project", "create", "CLI Test Project", "--description", "CLI Project Desc"])
    assert c_res.exit_code == 0
    assert "CLI Test Project" in c_res.output

    l_res = runner.invoke(app, ["project", "list"])
    assert l_res.exit_code == 0
    assert "CLI Test Project" in l_res.output


def test_cli_target_commands():
    """Verify target add, list, and scope boundary queries."""
    a_res = runner.invoke(app, ["target", "add", "cli-test.example.com", "--type", "DOMAIN"])
    assert a_res.exit_code == 0
    assert "cli-test.example.com" in a_res.output

    l_res = runner.invoke(app, ["target", "list"])
    assert l_res.exit_code == 0

    s_res = runner.invoke(app, ["target", "scope"])
    assert s_res.exit_code == 0


@patch("reconx.core.recon.dns_intel.DNSIntelligenceEngine.resolve_all_records", new_callable=AsyncMock)
def test_cli_recon_dns(mock_dns):
    mock_dns.return_value = {
        "domain": "example.com",
        "records": {"A": ["93.184.216.34"], "NS": ["ns1.example.com"]},
        "status": "SUCCESS",
    }
    res = runner.invoke(app, ["recon", "domain", "example.com"])
    assert res.exit_code == 0
    assert "93.184.216.34" in res.output


@patch("reconx.core.recon.dns_intel.DNSIntelligenceEngine.whois_lookup", new_callable=AsyncMock)
def test_cli_recon_whois(mock_whois):
    mock_whois.return_value = {
        "domain": "example.com",
        "registrar": "ICANN Reserved",
        "created_date": "1995-08-14",
        "nameservers": ["a.iana-servers.net"],
        "status": "SUCCESS",
    }
    res = runner.invoke(app, ["recon", "whois", "example.com"])
    assert res.exit_code == 0
    assert "ICANN Reserved" in res.output


@patch("reconx.core.recon.email_intel.EmailIntelligenceEngine.analyze_domain", new_callable=AsyncMock)
def test_cli_recon_email(mock_email):
    mock_email.return_value = {
        "domain": "example.com",
        "mx_records": [{"preference": 10, "exchange": "mail.example.com"}],
        "spf": {"found": True, "data": {"policy_strength": "STRICT_HARDFAIL", "all_qualifier": "-all"}},
        "dmarc": {"found": True, "data": {"policy": "reject", "policy_strength": "STRICT_REJECT"}},
        "dkim": {"found_records": [{"selector": "google"}]},
        "posture_summary": {"overall_status": "COMPREHENSIVE"},
    }
    res = runner.invoke(app, ["recon", "email", "example.com"])
    assert res.exit_code == 0
    assert "Email Security Intelligence for example.com" in res.output
    assert "COMPREHENSIVE" in res.output


def test_cli_recon_permutations():
    res = runner.invoke(app, ["recon", "permutations", "example.com", "--limit", "5"])
    assert res.exit_code == 0
    assert "Subdomain Permutations for example.com" in res.output
    assert "example.com" in res.output


@patch("reconx.core.recon.network_enum.NetworkEnumerationEngine.scan_host_ports", new_callable=AsyncMock)
def test_cli_enum_ports(mock_scan):
    mock_scan.return_value = {
        "host": "example.com",
        "ip": "93.184.216.34",
        "services": [{"port": 80, "protocol": "tcp", "state": "open", "service": "http", "rtt_ms": 15.2}],
        "scanned_ports_count": 100,
        "elapsed_seconds": 0.5,
    }
    res = runner.invoke(app, ["enum", "ports", "example.com"])
    assert res.exit_code == 0
    assert "80" in res.output


@patch("reconx.core.recon.web_enum.WebEnumerationEngine.probe_url", new_callable=AsyncMock)
def test_cli_web_probe(mock_probe):
    mock_probe.return_value = {
        "origin": "https://example.com",
        "status_code": 200,
        "title": "Example Domain",
        "server": "ECS",
        "content_type": "text/html",
        "content_length": 1256,
        "technologies": [{"name": "Cloudflare", "category": "CDN"}],
        "security_headers": {"Strict-Transport-Security": "max-age=31536000"},
    }
    res = runner.invoke(app, ["web", "probe", "https://example.com"])
    assert res.exit_code == 0
    assert "Example Domain" in res.output


@patch("reconx.core.recon.crawler_discovery.CrawlerDiscoveryEngine.crawl", new_callable=AsyncMock)
def test_cli_crawl_commands(mock_crawl):
    mock_crawl.return_value = {
        "root_url": "https://example.com",
        "pages_visited": 3,
        "endpoints": [{"path": "/login", "url": "https://example.com/login", "status": 200, "content_type": "text/html"}],
        "forms": [{"page_url": "https://example.com/login", "action": "/login", "method": "POST", "inputs": ["username", "password"]}],
        "parameters": [{"name": "q", "endpoints": ["/search"]}],
        "api_routes": ["/api/v1/users"],
        "scripts": ["https://example.com/app.js"],
        "external_links": ["https://partner.com"],
        "static_assets": ["/logo.png"],
    }
    res_start = runner.invoke(app, ["crawl", "start", "example.com", "--max-pages", "5"])
    assert res_start.exit_code == 0
    assert "/login" in res_start.output

    res_forms = runner.invoke(app, ["crawl", "forms", "example.com"])
    assert res_forms.exit_code == 0
    assert "username" in res_forms.output

    res_api = runner.invoke(app, ["crawl", "api-references", "example.com"])
    assert res_api.exit_code == 0
    assert "/api/v1/users" in res_api.output


@patch("reconx.core.recon.js_intel.JavaScriptIntelligenceEngine.analyze_script_url", new_callable=AsyncMock)
def test_cli_js_commands(mock_js):
    mock_js.return_value = {
        "script_url": "https://example.com/bundle.js",
        "filename": "bundle.js",
        "size_bytes": 1024,
        "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "has_source_map": True,
        "source_map_url": "https://example.com/bundle.js.map",
        "extracted_endpoints": ["/api/v1/auth", "/api/v1/data"],
        "extracted_routes": [{"route": "/dashboard", "status": "UNVERIFIED_STATIC_OBSERVATION"}],
        "extracted_parameters": ["token", "userId"],
        "detected_libraries": ["React", "Axios"],
        "config_keys": [{"key": "apiKey", "value_preview": "[REDACTED]"}],
        "classification": "UNVERIFIED_STATIC_OBSERVATION",
    }
    res_an = runner.invoke(app, ["js", "analyze", "https://example.com/bundle.js"])
    assert res_an.exit_code == 0
    assert "bundle.js" in res_an.output
    assert "React" in res_an.output

    res_ep = runner.invoke(app, ["js", "endpoints", "https://example.com/bundle.js"])
    assert res_ep.exit_code == 0
    assert "/api/v1/auth" in res_ep.output

    res_sm = runner.invoke(app, ["js", "sourcemaps", "https://example.com/bundle.js"])
    assert res_sm.exit_code == 0
    assert "bundle.js.map" in res_sm.output


@patch("reconx.core.recon.fuzzing_engine.FuzzingEngine.fuzz", new_callable=AsyncMock)
@patch("reconx.core.recon.fuzzing_engine.FuzzingEngine.calibrate_wildcard", new_callable=AsyncMock)
def test_cli_fuzz_commands(mock_calib, mock_fuzz):
    mock_calib.return_value = {
        "has_wildcard": False,
        "baseline_status": 404,
        "baseline_size": 150,
        "wildcard_url": "https://example.com/_wildcard_test",
    }
    mock_fuzz.return_value = {
        "base_url": "https://example.com",
        "mode": "DIR",
        "requests_sent": 20,
        "elapsed_seconds": 0.4,
        "discoveries_count": 2,
        "wildcard_calibration": {"has_wildcard": False},
        "discoveries": [
            {"path": "/admin", "url": "https://example.com/admin", "status_code": 200, "content_length": 512, "word": "admin"},
            {"path": "/api", "url": "https://example.com/api", "status_code": 200, "content_length": 256, "word": "api"},
        ],
    }

    res_dir = runner.invoke(app, ["fuzz", "directories", "example.com", "--max-words", "10"])
    assert res_dir.exit_code == 0
    assert "/admin" in res_dir.output

    res_cal = runner.invoke(app, ["fuzz", "calibrate", "example.com"])
    assert res_cal.exit_code == 0
    assert "Clean 404" in res_cal.output


def test_cli_intel_commands():
    """Verify intel overview, graph, and assets with database."""
    res_ov = runner.invoke(app, ["intel", "overview"])
    assert res_ov.exit_code == 0

    res_gr = runner.invoke(app, ["intel", "graph", "--limit", "10"])
    assert res_gr.exit_code == 0

    res_as = runner.invoke(app, ["intel", "assets", "--limit", "10"])
    assert res_as.exit_code == 0


def test_cli_history_commands():
    """Verify history snapshot creation, list, and timeline."""
    res_snap = runner.invoke(app, ["history", "snapshot", "--label", "Automated CLI Test Snapshot"])
    assert res_snap.exit_code == 0
    assert "Snapshot Successfully Created" in res_snap.output

    res_list = runner.invoke(app, ["history", "list"])
    assert res_list.exit_code == 0
    assert "Automated CLI Test" in res_list.output

    res_time = runner.invoke(app, ["history", "timeline", "--limit", "10"])
    assert res_time.exit_code == 0


def test_cli_report_commands(tmp_path):
    """Verify report generation in markdown, json, formats, and export."""
    res_fmt = runner.invoke(app, ["report", "formats"])
    assert res_fmt.exit_code == 0
    assert "markdown" in res_fmt.output
    assert "json" in res_fmt.output

    out_file = tmp_path / "test_report.md"
    res_gen = runner.invoke(app, ["report", "generate", "--format", "markdown", "--output", str(out_file)])
    assert res_gen.exit_code == 0
    assert out_file.exists()
    content = out_file.read_text(encoding="utf-8")
    assert "RECONX" in content


def test_cli_workflow_commands():
    """Verify workflow list, show, and validate."""
    res_list = runner.invoke(app, ["workflow", "list"])
    assert res_list.exit_code == 0
    assert "passive_recon" in res_list.output

    res_show = runner.invoke(app, ["workflow", "show", "passive_recon"])
    assert res_show.exit_code == 0
    assert "tasks:" in res_show.output

    res_val = runner.invoke(app, ["workflow", "validate", "passive_recon"])
    assert res_val.exit_code == 0
    assert "VALID" in res_val.output


def test_cli_dashboard_status():
    """Verify dashboard status check command."""
    res_st = runner.invoke(app, ["dashboard", "status", "--port", "65432"])
    assert res_st.exit_code == 0
    assert "OFFLINE" in res_st.output or "ONLINE" in res_st.output
