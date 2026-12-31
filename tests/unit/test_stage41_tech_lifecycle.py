"""
ReconX Stage 41 — Comprehensive Technology Lifecycle, Version Intelligence, Support Status,
Stage 37/38/39/40 Integration, 52-Parameter Parity, CLI, Authenticated REST API & Dashboard V2 Tests.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.external_intel.providers.base import ProviderHttpRequest
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault
from reconx.core.http.models import HttpHeaderObservation, HttpMethod, HttpResponseObservation, HttpStatusClass, RedirectChain, ResponseCategory
from reconx.core.infra_intel.persistence import InfraIntelRepository
from reconx.core.infra_intel.service import InfraIntelService
from reconx.core.parameters.definitions import ParameterType
from reconx.core.parameters.registry import parameter_registry
from reconx.core.tech_intel.persistence import TechIntelRepository
from reconx.core.tech_intel.service import TechIntelService
from reconx.core.tech_lifecycle import (
    ConfigValueSource,
    ConflictKind,
    LifecycleChangeType,
    LifecycleStatus,
    LifecycleVersionEngine,
    MANDATORY_LIFECYCLE_GUARDS,
    ReleaseChannel,
    STAGE41_PROFILES,
    TechLifecycleCategory,
    TechLifecycleRepository,
    TechLifecycleService,
    VendorProductCatalogue,
    VersionComparisonOutcome,
    VersionFormat,
    VersionIdentificationConfidence,
    get_stage41_parameter_schema,
    map_vendor_terminology,
    resolve_stage41_config,
)
from reconx.core.versions.models import ServiceVersionObservation, VersionConfidence, VersionDisclosureState


def _make_svc(tmp_path: Path, name: str = "tl_test.db") -> TechLifecycleService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return TechLifecycleService(
        catalogue=VendorProductCatalogue(),
        repository=TechLifecycleRepository(engine=eng),
        ext_registry=ExternalProviderRegistry(),
        ext_vault=LocalSecretVault(key_file=tmp_path / f"{name}.key"),
        ext_quota=QuotaRateLimitManager(),
    )


def test_stage41_taxonomy_and_product_non_conflation():
    assert len(set(TechLifecycleCategory)) == 18
    cat = VendorProductCatalogue()

    # Never merge distinct products cleanly despite similar names!
    p_ng = cat.match_product("nginx")
    p_or = cat.match_product("openresty")
    assert p_ng.product_id == "nginx" and p_or.product_id == "openresty"
    assert p_ng.vendor_name != p_or.vendor_name

    p_my = cat.match_product("mysql")
    p_md = cat.match_product("mariadb")
    assert p_my.product_id != p_md.product_id

    p_java = cat.match_product("java")
    p_react = cat.match_product("react")
    p_rn = cat.match_product("react-native")
    assert p_java.product_id == "java" and p_react.product_id == "react" and p_rn.product_id == "react-native"

    assert p_ng.official_website and p_ng.lifecycle_policy_url
    assert cat.match_product("unknown-custom-widget") is None


def test_stage41_version_normalization_and_non_fabrication():
    # SemVer
    v_sv = LifecycleVersionEngine.parse_version("v1.24.3", source_confidence_kind="explicit_disclosed")
    assert v_sv.version_format == VersionFormat.SEMVER
    assert v_sv.normalized_version == "1.24.3"
    assert (v_sv.major, v_sv.minor, v_sv.patch) == (1, 24, 3)
    assert v_sv.version_id_confidence == VersionIdentificationConfidence.EXACT_CONFIRMED_DIRECT

    # Strict non-fabrication: "5.4" MUST stay "5.4" with patch=None, NEVER "5.4.0"!
    v_part = LifecycleVersionEngine.parse_version("5.4")
    assert v_part.original_version == "5.4"
    assert v_part.normalized_version == "5.4"
    assert v_part.major == 5 and v_part.minor == 4 and v_part.patch is None
    assert v_part.version_format == VersionFormat.PARTIAL_MAJOR_MINOR

    # Major-only
    v_maj = LifecycleVersionEngine.parse_version("20")
    assert v_maj.version_format == VersionFormat.MAJOR_ONLY
    assert v_maj.version_id_confidence == VersionIdentificationConfidence.MAJOR_ONLY

    # CalVer
    v_cal = LifecycleVersionEngine.parse_version("2024.04.1")
    assert v_cal.version_format == VersionFormat.CALVER
    assert (v_cal.major, v_cal.minor, v_cal.patch) == (2024, 4, 1)

    # OpenSSH p-release + distro suffix
    v_ssh = LifecycleVersionEngine.parse_version("8.9p1 Ubuntu-3ubuntu0.10")
    assert v_ssh.version_format == VersionFormat.OPENSSH_P_RELEASE
    assert v_ssh.distribution_suffix == "Ubuntu-3ubuntu0.10"
    assert v_ssh.normalized_version == "8.9p1"

    # Pre-release channel + build ID
    v_beta = LifecycleVersionEngine.parse_version("3.14.0-rc2+build.99")
    assert v_beta.release_channel == ReleaseChannel.RC
    assert v_beta.build_or_revision == "build.99"

    # Version range
    v_rng = LifecycleVersionEngine.parse_version(">=18.0 <19.0")
    assert v_rng.version_format == VersionFormat.VERSION_RANGE
    assert v_rng.version_id_confidence == VersionIdentificationConfidence.VERSION_RANGE

    # Unknown & unparseable
    v_miss = LifecycleVersionEngine.parse_version(None)
    assert v_miss.version_id_confidence == VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN
    v_unp = LifecycleVersionEngine.parse_version("custom-enterprise-build")
    assert v_unp.version_id_confidence == VersionIdentificationConfidence.UNVERIFIED


def test_stage41_version_comparison_scheme_aware():
    v_cal = LifecycleVersionEngine.parse_version("2024.04")
    out_inc, _ = LifecycleVersionEngine.compare_versions(v_cal, "3.12.5")
    assert out_inc == VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE

    v_part = LifecycleVersionEngine.parse_version("5.4")
    out_p, _ = LifecycleVersionEngine.compare_versions(v_part, "5.4.9")
    assert out_p == VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE

    out_newer, _ = LifecycleVersionEngine.compare_versions(v_part, "6.0.0", "6.0.0")
    assert out_newer == VersionComparisonOutcome.NEWER_SUPPORTED_RELEASE_AVAILABLE


def test_stage41_lifecycle_rules_dates_conflicts_and_non_vuln(tmp_path):
    svc = _make_svc(tmp_path, "rules.db")

    assert map_vendor_terminology("Active LTS") == LifecycleStatus.SUPPORTED
    assert map_vendor_terminology("Security Support Only") == LifecycleStatus.SECURITY_MAINTENANCE_ONLY
    assert map_vendor_terminology("EOL") == LifecycleStatus.END_OF_LIFE

    # Evaluate Node 20 dynamically BEFORE vs AFTER its EOL 2026-04-30!
    s_early = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-01-15", "enable_graph_integration": False},
        raw_detections=[{"technology": "Node.js", "version": "20.11.0"}],
    )
    assert s_early.evaluations[0].lifecycle_status == LifecycleStatus.MAINTENANCE_ONLY

    s_after = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-11-28", "enable_graph_integration": False},
        raw_detections=[{"technology": "Node.js", "version": "20.11.0"}],
    )
    assert s_after.evaluations[0].lifecycle_status == LifecycleStatus.END_OF_LIFE
    assert s_after.evaluations[0].vulnerability_status == "not_assessed_by_lifecycle_stage"

    # Unknown product / unmatched branch NEVER guesses EOL!
    s_unk = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"enable_graph_integration": False},
        raw_detections=[{"technology": "Nginx", "version": "1.99.0"}],
    )
    assert s_unk.evaluations[0].lifecycle_status == LifecycleStatus.UNKNOWN

    # Multi-source date conflict triggers CONFLICTING_INFORMATION cleanly under conservative policy
    svc.import_local_dataset(
        json.dumps(
            {
                "policies": [
                    {
                        "product_id": "nginx",
                        "branch_cycle": "1.26",
                        "lifecycle_status": "supported",
                        "eol_effective_date": "2027-12-31",
                        "date_source": "alt_mirror_feed",
                        "date_confidence": "provider_reported",
                    }
                ]
            }
        ),
        source_label="alt_mirror",
    )
    s_conf = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-11-28", "enable_graph_integration": False},
        raw_detections=[
            {"technology": "Nginx", "version": "1.26.2", "source_stage": "stage38"},
            {"technology": "Nginx", "version": "1.26.1", "source_stage": "stage20"},
        ],
    )
    kinds = {c.conflict_kind for c in s_conf.conflicts}
    assert ConflictKind.VERSION_CONFLICT in kinds
    assert ConflictKind.LIFECYCLE_DATE_CONFLICT in kinds
    assert s_conf.evaluations[0].lifecycle_status == LifecycleStatus.CONFLICTING_INFORMATION


def test_stage41_freshness_ttl_enforcement(tmp_path):
    svc = _make_svc(tmp_path, "freshness.db")
    # Age local nginx policies artificially past 7-day local TTL
    old_dt = datetime.now(timezone.utc) - timedelta(days=30)
    for pol in svc.catalogue.policies["nginx"]:
        pol.collected_at = old_dt

    s_allow = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-11-28", "allow_stale_lifecycle_data": True, "enable_graph_integration": False},
        raw_detections=[{"technology": "Nginx", "version": "1.24.0"}],
    )
    assert s_allow.evaluations[0].freshness_state == "stale"

    s_strict = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-11-28", "allow_stale_lifecycle_data": False, "enable_graph_integration": False},
        raw_detections=[{"technology": "Nginx", "version": "1.24.0"}],
    )
    assert s_strict.evaluations[0].lifecycle_status == LifecycleStatus.UNKNOWN


def test_stage41_stage38_39_20_integration_and_graph(tmp_path):
    s38 = TechIntelService(db_url=f"sqlite:///{tmp_path / 's38.db'}")
    s38_sess = s38.build_technology_inventory(
        "web.example.com",
        http_observations=[
            HttpResponseObservation(
                observation_id="obs-s41-1",
                target="web.example.com",
                requested_url="https://web.example.com/",
                final_url="https://web.example.com/",
                method=HttpMethod.GET,
                status_code=200,
                status_class=HttpStatusClass.SUCCESS,
                response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
                redirect_chain=RedirectChain(initial_url="https://web.example.com/", final_url="https://web.example.com/"),
                headers={"Server": "nginx/1.24.0", "X-Powered-By": "PHP/8.2.15"},
                header_observations=[
                    HttpHeaderObservation(name="server", original_name="Server", value="nginx/1.24.0"),
                    HttpHeaderObservation(name="x-powered-by", original_name="X-Powered-By", value="PHP/8.2.15"),
                ],
            )
        ],
    )
    s39 = InfraIntelService(db_url=f"sqlite:///{tmp_path / 's39.db'}")
    s39_sess = s39.analyze_infrastructure("web.example.com")

    sv20 = ServiceVersionObservation(
        asset_id="version:93.184.216.34:22/tcp",
        execution_id="exec-s41-1",
        target="web.example.com",
        canonical_ip="93.184.216.34",
        port=22,
        protocol="ssh",
        service_name="ssh",
        product="OpenSSH",
        original_version="8.9p1 Ubuntu-3ubuntu0.10",
        disclosure_state=VersionDisclosureState.EXPLICIT,
        confidence=VersionConfidence.CONFIRMED,
        confidence_score=0.95,
    )

    svc = _make_svc(tmp_path, "integ.db")
    with (
        patch("reconx.core.tech_lifecycle.ingestion.tech_intel_service", s38),
        patch("reconx.core.tech_lifecycle.ingestion.infra_intel_service", s39),
    ):
        sess = svc.evaluate_target(
            "web.example.com",
            stage38_session_id=s38_sess.session_id,
            stage39_session_id=s39_sess.session_id,
            stage20_observations=[sv20],
            explicit_overrides={"as_of_date": "2026-11-28", "enable_graph_integration": True},
        )
    names = {e.product_name for e in sess.evaluations}
    assert "Nginx" in names and "OpenSSH" in names
    assert sess.graph_metrics.get("nodes_added", 0) >= 4


def test_stage41_all_7_external_lifecycle_adapters_and_consent_gate(tmp_path):
    svc = _make_svc(tmp_path, "ext7.db")

    # Without explicit consent, external refresh MUST be blocked with zero HTTP calls!
    called = []

    def mock_ext(pid: str, req: ProviderHttpRequest, _t: float, _m: int):
        called.append(pid)
        if pid == "endoflife_date":
            return 200, {}, json.dumps({
                "result": {
                    "releases": [
                        {"name": "1.26", "releaseDate": "2024-04-23", "isEol": False, "eolFrom": "2027-04-30", "isMaintained": True, "isEoas": False, "latest": {"name": "1.26.4", "releaseDate": "2026-11-01"}}
                    ]
                }
            })
        if pid == "github_releases":
            return 200, {"x-ratelimit-remaining": "4999"}, json.dumps([{"tag_name": "v1.27.3", "prerelease": False, "published_at": "2026-11-10T00:00:00Z"}])
        if pid == "nodejs_dist":
            return 200, {}, json.dumps([{"version": "v22.15.0", "date": "2026-11-05", "lts": "Jod", "security": True}])
        if pid == "pypi_json":
            return 200, {}, json.dumps({"info": {"name": "Django", "version": "5.2.1", "package_url": "https://pypi.org/project/Django/"}})
        if pid == "npm_registry":
            return 200, {}, json.dumps({"dist-tags": {"latest": "19.1.0"}, "time": {"19.1.0": "2026-10-15T00:00:00Z"}})
        if pid == "python_devguide":
            return 200, {}, json.dumps({"3.13": {"status": "bugfix", "first_release": "2024-10-07", "end_of_life": "2029-10-31"}})
        if pid == "php_releases":
            return 200, {}, json.dumps({"8": {"version": "8.4.6", "date": "2026-11-12"}})
        return 404, {}, "{}"

    blocked = svc.refresh_external_sources(product_ids=["nginx"], confirm_external_disclosure=False, http_fetcher=mock_ext)
    assert blocked[0].status == "blocked_disclosure_required"
    assert called == []

    # With explicit consent across all 7 Stage 40 sources
    recs = svc.refresh_external_sources(
        product_ids=["nginx", "nodejs", "django", "react", "python", "php"],
        confirm_external_disclosure=True,
        http_fetcher=mock_ext,
    )
    assert len(called) >= 7
    assert all(r.status == "completed" for r in recs)
    assert any(r.version_str == "22.15.0" for r in svc.catalogue.get_releases("nodejs"))


def test_stage41_historical_diff_and_non_removal_distinction(tmp_path):
    svc = _make_svc(tmp_path, "history.db")
    s1 = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-01-15", "enable_graph_integration": False},
        raw_detections=[
            {"technology": "Node.js", "version": "20.11.0"},
            {"technology": "Redis", "version": "7.4.1"},
        ],
    )
    s2 = svc.evaluate_target(
        "app.example.com",
        explicit_overrides={"as_of_date": "2026-11-28", "enable_graph_integration": False},
        raw_detections=[
            {"technology": "Node.js", "version": "20.19.0"},
            {"technology": "Django", "version": "5.1.7"},
        ],
    )
    diff = svc.diff_sessions(s1.session_id, s2.session_id)
    types = {c.change_type for c in diff.changes}
    assert LifecycleChangeType.VERSION_CHANGED in types
    assert LifecycleChangeType.LIFECYCLE_STATUS_CHANGED in types
    assert LifecycleChangeType.TECH_NEWLY_DETECTED in types
    # Missing Redis MUST be NOT_OBSERVED_IN_LATER_SCAN, NEVER TECH_CONFIRMED_REMOVED
    assert LifecycleChangeType.NOT_OBSERVED_IN_LATER_SCAN in types
    assert LifecycleChangeType.TECH_CONFIRMED_REMOVED not in types


def test_stage41_complete_52_parameter_parity_booleans_and_guards():
    schema = get_stage41_parameter_schema()
    assert "tech_lifecycle" in parameter_registry.list_subsystem_schemas()
    assert schema.total_parameters == 52
    assert schema.boolean_count == 38
    assert schema.non_boolean_count == 14

    for pid, pdef in schema.parameters.items():
        if pdef.param_type != ParameterType.BOOLEAN:
            continue
        _, fl_on, _ = resolve_stage41_config(explicit_overrides={pid: True})
        assert fl_on[pid].value is True and fl_on[pid].source == ConfigValueSource.EXPLICITLY_ON

        _, fl_off, warns = resolve_stage41_config(explicit_overrides={pid: False})
        if pid in MANDATORY_LIFECYCLE_GUARDS:
            assert fl_off[pid].value is True and len(warns) >= 1
        else:
            assert fl_off[pid].value is False and fl_off[pid].source == ConfigValueSource.EXPLICITLY_OFF

    dash = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", dash, flags=re.MULTILINE)
    cat = json.loads(m.group(1))
    assert "tech_lifecycle" in cat
    assert {p["id"] for p in cat["tech_lifecycle"]["parameters"]} == {f"tech_lifecycle.{k}" for k in schema.parameters}


def test_stage41_cli_commands_and_json_outputs(tmp_path):
    svc = _make_svc(tmp_path, "cli_tl.db")
    runner = CliRunner()
    dets_file = tmp_path / "dets.json"
    dets_file.write_text(json.dumps([{"technology": "Python", "version": "3.9.18", "application": "api.example.com"}]))

    with patch("reconx.cli.tech_lifecycle.tech_lifecycle_service", svc):
        r1 = runner.invoke(cli_app, ["tech-lifecycle", "profiles", "--json-out"])
        assert r1.exit_code == 0 and len(json.loads(r1.output)["profiles"]) == len(STAGE41_PROFILES)

        r2 = runner.invoke(cli_app, ["eol", "catalogue", "--search", "nginx", "--json-out"])
        assert r2.exit_code == 0 and any(x["product_id"] == "nginx" for x in json.loads(r2.output))

        r3 = runner.invoke(
            cli_app,
            ["tech-lifecycle", "evaluate", "-t", "api.example.com", "--as-of-date", "2026-11-28", "--detections-json", str(dets_file), "--no-graph", "--json-out"],
        )
        assert r3.exit_code == 0
        out = json.loads(r3.output)
        assert out["summary_counts"]["end_of_life_or_unsupported"] == 1
        sid = out["session_id"]

        out_md = tmp_path / "eol.md"
        r4 = runner.invoke(cli_app, ["tech-lifecycle", "export", sid, "--report-kind", "end_of_life", "--fmt", "markdown", "--out", str(out_md)])
        assert r4.exit_code == 0 and "Python" in out_md.read_text(encoding="utf-8")


def test_stage41_rest_api_auth_routes_and_dashboard_v2(tmp_path, monkeypatch):
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    svc = _make_svc(tmp_path, "api_tl.db")
    user = SimpleNamespace(id=1, username="tl_op", role="admin", is_active=True)
    client = TestClient(fastapi_app)

    assert client.get("/api/v1/tech-lifecycle/profiles").status_code == 401
    assert client.post("/api/v1/tech-lifecycle/evaluate", json={"target": "example.com"}).status_code == 401

    fastapi_app.dependency_overrides[get_current_user] = lambda: user
    fastapi_app.dependency_overrides[require_operator] = lambda: user
    try:
        with patch("reconx.api.routes.tech_lifecycle.tech_lifecycle_service", svc):
            assert client.get("/api/v1/tech-lifecycle/profiles").json()["schema_summary"]["total_parameters"] == 52
            assert client.get("/api/v1/tech-lifecycle/catalogue").json()["total"] >= 30

            ev = client.post(
                "/api/v1/tech-lifecycle/evaluate",
                json={
                    "target": "web.example.com",
                    "raw_detections": [{"technology": "PHP", "version": "7.4.33"}],
                    "explicit_options": {"as_of_date": "2026-11-28", "enable_graph_integration": False},
                },
            )
            assert ev.status_code == 200
            sid = ev.json()["session_id"]
            assert ev.json()["evaluations"][0]["lifecycle_status"] == "end_of_life"

            tl = client.get(f"/api/v1/tech-lifecycle/sessions/{sid}/timeline")
            assert tl.status_code == 200 and len(tl.json()["timeline"]) == 1

            exp = client.get(f"/api/v1/tech-lifecycle/sessions/{sid}/export?fmt=html&report_kind=end_of_life")
            assert exp.status_code == 200 and exp.headers.get("X-Content-Type-Options") == "nosniff"
    finally:
        fastapi_app.dependency_overrides.clear()

    dash = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    for marker in (
        "stage41LifecycleSection",
        "Tech Lifecycle & EOL (Stage 41)",
        "tech_lifecycle.never_infer_vulnerability_from_lifecycle",
        "runStage41Evaluation",
        "saveNonSecretToolConfigToStorage",
        "restoreNonSecretToolConfigFromStorage",
    ):
        assert marker in dash

    scripts = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", dash, flags=re.DOTALL | re.IGNORECASE))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write(scripts)
        tmp_js = tf.name
    try:
        proc = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
    finally:
        Path(tmp_js).unlink(missing_ok=True)
