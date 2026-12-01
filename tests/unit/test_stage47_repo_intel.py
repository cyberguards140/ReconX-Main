"""
Stage 47 Comprehensive Functional, Manifest, Enrichment, History & Graph Tests.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
import pytest
from sqlalchemy import create_engine, text

from reconx.core.graph_explorer.models import GraphFilterSpec, GraphProjectionType
from reconx.core.graph_explorer.service import GraphExplorerService
from reconx.core.repo_intel import (
    DependencyState,
    Ecosystem,
    ExposureClassification,
    RepoIntelService,
    RepoPlatform,
    RepoReferenceType,
    RepoVisibility,
    SUPPORTED_MANIFEST_FORMATS,
    ensure_stage47_providers_registered,
    extract_repository_urls_from_text,
    normalize_repository_reference,
    parse_manifest_content,
)


def _create_isolated_stage47_db(tmp_path: Path):
    db_file = tmp_path / "stage47_isolated.db"
    engine = create_engine(f"sqlite:///{db_file}")
    mig_path = Path(__file__).resolve().parents[2] / "migrations" / "versions" / "p400_38_stage47_repository_metadata_intelligence.py"
    spec = importlib.util.spec_from_file_location("p400_38_mod", mig_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with engine.begin() as conn:
        ctx = MigrationContext.configure(conn)
        op = Operations(ctx)
        mod_op_orig = mod.op
        mod.op = op
        try:
            mod.upgrade()
        finally:
            mod.op = mod_op_orig
    return engine


def test_multi_platform_url_normalization_and_fork_preservation():
    cases = [
        ("https://github.com/Acme-Org/WebApp.git", RepoPlatform.GITHUB, "https://github.com/acme-org/webapp", RepoReferenceType.REPOSITORY_ROOT, None, None),
        ("https://raw.githubusercontent.com/Acme-Org/WebApp/abcdef123456/src/app.js", RepoPlatform.GITHUB, "https://github.com/acme-org/webapp", RepoReferenceType.FILE_PATH, None, "abcdef123456"),
        ("https://api.github.com/repos/Acme-Org/WebApp/releases", RepoPlatform.GITHUB, "https://github.com/acme-org/webapp", RepoReferenceType.RELEASE_PAGE, None, None),
        ("https://gitlab.com/corp/platform/team/service/-/tree/release-2.0/cmd", RepoPlatform.GITLAB, "https://gitlab.com/corp/platform/team/service", RepoReferenceType.FILE_PATH, "release-2.0", None),
        ("https://bitbucket.org/acmews/core-api/src/main/README.md", RepoPlatform.BITBUCKET, "https://bitbucket.org/acmews/core-api", RepoReferenceType.FILE_PATH, "main", None),
        ("https://codeberg.org/openorg/tool/src/tag/v1.4.0", RepoPlatform.CODEBERG, "https://codeberg.org/openorg/tool", RepoReferenceType.TAG_REFERENCE, "v1.4.0", None),
        ("git@git.internal.corp:infra/deploy.git", RepoPlatform.SELF_HOSTED_GIT, "https://git.internal.corp/infra/deploy", RepoReferenceType.REPOSITORY_ROOT, None, None),
    ]
    for raw, exp_plat, exp_can, exp_type, exp_bt, exp_sha in cases:
        res = normalize_repository_reference(raw, custom_git_hosts=["git.internal.corp"])
        assert res is not None, raw
        assert res.platform == exp_plat
        assert res.canonical_url == exp_can
        assert res.reference_type == exp_type
        assert res.branch_or_tag == exp_bt
        assert res.commit_sha == exp_sha

    # Forks must stay canonically distinct
    upstream = normalize_repository_reference("https://github.com/acme-org/webapp")
    forked = normalize_repository_reference("https://github.com/contributor-dev/webapp")
    assert upstream and forked and upstream.canonical_url != forked.canonical_url

    found = extract_repository_urls_from_text("See https://github.com/acme/portal and https://gist.github.com/dev/123456abcd for notes.")
    assert len(found) == 2


def test_all_18_manifest_and_lockfile_formats_plus_ecosystem_isolation():
    samples = {
        "package.json": ('{"name":"app","license":"MIT","repository":{"url":"git+https://github.com/acme/web.git"},"dependencies":{"requests":"^2.0.0"},"devDependencies":{"vitest":"^1.0.0"}}', Ecosystem.NPM, False, 2),
        "package-lock.json": ('{"name":"app","lockfileVersion":3,"packages":{"":{"license":"MIT"},"node_modules/lodash":{"version":"4.17.21"}}}', Ecosystem.NPM, True, 1),
        "pnpm-lock.yaml": ("lockfileVersion: '6.0'\npackages:\n  /@scope/pkg@1.2.3:\n    resolution: {}\n", Ecosystem.NPM, True, 1),
        "yarn.lock": ('"@scope/pkg@^1.0.0":\n  version "1.2.4"\n', Ecosystem.NPM, True, 1),
        "requirements.txt": ("requests==2.32.0\nflask>=3.0\n", Ecosystem.PYPI, False, 2),
        "pyproject.toml": ('[project]\nname="svc"\ndependencies=["fastapi>=0.115.0"]\n[project.urls]\nRepository="https://github.com/acme/svc"\n', Ecosystem.PYPI, False, 1),
        "Pipfile.lock": ('{"default":{"httpx":{"version":"==0.27.2"}},"develop":{"pytest":{"version":"==8.3.0"}}}', Ecosystem.PYPI, True, 2),
        "poetry.lock": ('[[package]]\nname = "pydantic"\nversion = "2.9.2"\ncategory = "main"\n', Ecosystem.PYPI, True, 1),
        "Cargo.toml": ('[package]\nname="eng"\nlicense="Apache-2.0"\nrepository="https://github.com/acme/eng"\n[dependencies]\nserde="1.0"\n', Ecosystem.CARGO, False, 1),
        "Cargo.lock": ('[[package]]\nname = "tokio"\nversion = "1.40.0"\n', Ecosystem.CARGO, True, 1),
        "go.mod": ("module github.com/acme/gw\nrequire (\n\tgithub.com/gin-gonic/gin v1.10.0\n)\n", Ecosystem.GO, False, 1),
        "go.sum": ("github.com/gin-gonic/gin v1.10.0 h1:abc\ngithub.com/gin-gonic/gin v1.10.0/go.mod h1:def\n", Ecosystem.GO, True, 1),
        "pom.xml": ('<project><scm><url>https://github.com/acme/japp</url></scm><dependencies><dependency><groupId>org.slf4j</groupId><artifactId>slf4j-api</artifactId><version>2.0.12</version></dependency></dependencies></project>', Ecosystem.MAVEN, False, 1),
        "build.gradle": ('dependencies {\n  implementation "com.google.guava:guava:33.2.1-jre"\n  testImplementation "junit:junit:4.13.2"\n}\n', Ecosystem.GRADLE, False, 2),
        "Gemfile": ("source 'https://rubygems.org'\ngem 'rails', '~> 7.1.0'\n", Ecosystem.RUBYGEMS, False, 1),
        "Gemfile.lock": ("GEM\n  specs:\n    rack (3.1.0)\n", Ecosystem.RUBYGEMS, True, 1),
        "composer.json": ('{"require":{"php":"^8.2","symfony/http-foundation":"^7.1"},"license":"MIT"}', Ecosystem.COMPOSER, False, 1),
        "composer.lock": ('{"packages":[{"name":"monolog/monolog","version":"v3.7.0","license":["MIT"]}]}', Ecosystem.COMPOSER, True, 1),
    }
    assert set(samples.keys()) == set(SUPPORTED_MANIFEST_FORMATS)
    for fmt, (content, eco, exp_lock, exp_cnt) in samples.items():
        rec = parse_manifest_content(source_url=f"https://app.example.com/{fmt}", content=content)
        assert rec is not None, fmt
        assert rec.manifest_format == fmt
        assert rec.ecosystem == eco
        assert rec.is_lockfile == exp_lock
        assert len(rec.dependencies) == exp_cnt

    # Ecosystem isolation check: npm 'requests' vs PyPI 'requests'
    npm_rec = parse_manifest_content(source_url="https://app.example.com/package.json", content=samples["package.json"][0])
    pip_rec = parse_manifest_content(source_url="https://app.example.com/requirements.txt", content=samples["requirements.txt"][0])
    assert npm_rec and pip_rec
    assert npm_rec.dependencies[0].registry_url != pip_rec.dependencies[0].registry_url
    assert npm_rec.dependencies[0].dependency_state == DependencyState.DECLARED
    assert pip_rec.dependencies[0].dependency_state == DependencyState.LOCKED

    # Graceful malformed manifest recovery
    malformed = parse_manifest_content(source_url="https://app.example.com/package.json", content="{invalid_json")
    assert malformed is not None
    assert len(malformed.parse_warnings) == 1


def test_discovery_classifier_enrichment_correlation_history_and_stage46_graph(tmp_path: Path):
    engine = _create_isolated_stage47_db(tmp_path)
    provs = ensure_stage47_providers_registered(register_globally=False)
    assert set(provs.keys()) == {"github_public", "gitlab_public", "bitbucket_public", "codeberg_public", "pypi_json", "npm_registry"}

    fetch_calls = []

    def mock_fetcher(url: str, headers: dict, timeout: int):
        fetch_calls.append(url)
        if "api.github.com/repos/acme-sec/frontend" in url:
            return 200, json.dumps({
                "full_name": "acme-sec/frontend",
                "private": False,
                "default_branch": "main",
                "description": "Public web frontend",
                "language": "TypeScript",
                "license": {"spdx_id": "MIT"},
                "fork": False,
                "html_url": "https://github.com/acme-sec/frontend",
            })
        if "gitlab.com/api/v4/projects/" in url:
            return 404, ""  # simulate private / unaccessible project
        return 404, ""

    svc = RepoIntelService(engine, http_fetcher=mock_fetcher)
    res1 = svc.run_analysis(
        workspace_id="ws_stage47",
        target_scope="app.example.com",
        profile="public_repo_enriched",
        texts=[
            {
                "source_url": "https://app.example.com/.well-known/security.txt",
                "content": "Contact: security@example.com\nCanonical: https://github.com/acme-sec/frontend\nMirror: https://gitlab.com/acme-sec/private-mirror\n",
                "discovery_method": "well_known",
            },
            {
                "source_url": "https://app.example.com/static/main.js",
                "content": "var rev = 'a1b2c3d4e5f6'; /* webpackJsonp */ require('node_modules/@internal/auth-kit@1.0.2');\n//# sourceMappingURL=main.js.map\n",
                "discovery_method": "js_bundle",
            },
            {
                "source_url": "https://app.example.com/.git/HEAD",
                "content": "ref: refs/heads/main\n",
                "discovery_method": "git_metadata",
            },
        ],
        manifests=[
            {
                "source_url": "https://app.example.com/package.json",
                "content": '{"name":"frontend","repository":"https://github.com/acme-sec/frontend","dependencies":{"react":"^18.3.0","@internal/auth-kit":"1.0.2"}}',
            }
        ],
        headers_observations=[
            {"source_url": "https://app.example.com/static/main.js", "headers": {"SourceMap": "/static/main.js.map"}}
        ],
        sourcemap_payloads=[
            {"source_url": "https://app.example.com/static/main.js.map", "content": json.dumps({"version": 3, "sources": ["webpack:///src/index.ts", "../../etc/passwd"], "sourcesContent": ["console.log(1);"]})}
        ],
        include_db_passive=False,
    )
    assert res1["counts"]["repositories"] == 2
    assert res1["counts"]["build_artifacts"] >= 2
    assert res1["counts"]["correlations"] >= 4
    assert len(res1["history_events"]) >= 2

    repos_by_url = {r["canonical_url"]: r for r in res1["repositories"]}
    assert repos_by_url["https://github.com/acme-sec/frontend"]["visibility"] == RepoVisibility.PUBLIC_VERIFIED.value
    assert repos_by_url["https://gitlab.com/acme-sec/private-mirror"]["visibility"] == RepoVisibility.PRIVATE_OR_INACCESSIBLE.value

    # Ensure cache hits on repeat call (no second HTTP call for github_public)
    calls_before = len(fetch_calls)
    svc.run_analysis(
        workspace_id="ws_stage47",
        target_scope="app.example.com",
        profile="public_repo_enriched",
        texts=[{"source_url": "https://app.example.com/.well-known/security.txt", "content": "https://github.com/acme-sec/frontend"}],
        include_db_passive=False,
    )
    assert len([c for c in fetch_calls[calls_before:] if "api.github.com/repos/acme-sec/frontend" in c]) == 0

    # Zero inflation checks: security.txt -> intentional_public_info; .git/HEAD & sourcesContent -> sensitive_exposed_metadata
    exps = res1["exposures"]
    assert any(e["exposure_classification"] == ExposureClassification.INTENTIONAL_PUBLIC_INFO.value for e in exps)
    assert any(e["exposure_classification"] == ExposureClassification.SENSITIVE_EXPOSED_METADATA.value for e in exps)
    assert not any(e["exposure_classification"] == ExposureClassification.CRITICAL_SECRET_EXPOSURE.value for e in exps)

    # Stage 46 Graph Explorer repository_intelligence projection integration
    from reconx.core.graph_explorer.persistence import GraphVisualizationRepository

    graph_svc = GraphExplorerService(GraphVisualizationRepository(engine))
    g_res = graph_svc.query_graph(
        workspace_id="ws_stage47",
        explicit_overrides={"projection": GraphProjectionType.REPOSITORY_INTELLIGENCE.value},
    )
    assert any(n["entity_type"] == "repository" for n in g_res["nodes"])
    assert any(e["category"] == "repository" for e in g_res["edges"])
