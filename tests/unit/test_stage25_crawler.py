"""ReconX Stage 25 Unit & Integration Test Suite.

Exhaustive verification of URL normalization, scope validation, anti-SSRF defense,
HTML link extraction, form harvesting, robots.txt, sitemaps, frontier scheduling,
resource classification, graph relationships, differential comparison, CLI, API,
and Dashboard V2 layout invariance.
"""

import gzip
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.crawl import app as crawl_cli_app
from reconx.core.crawler.classifier import ResourceClassifier
from reconx.core.crawler.dedup import ResourceRelationshipMapper, UrlDeduplicator
from reconx.core.crawler.engine import CrawlerEngine
from reconx.core.crawler.extractor import HtmlLinkExtractor
from reconx.core.crawler.forms import FormMetadataExtractor
from reconx.core.crawler.frontier import UrlFrontier
from reconx.core.crawler.history import CrawlHistoryEngine
from reconx.core.crawler.models import (
    CrawlConfig,
    CrawlSession,
    CrawlStrategy,
    DiscoveredResource,
    FormField,
    FormMetadata,
    FrontierStatus,
    LinkObservation,
    LinkType,
    QueryHandlingPolicy,
    ResourceCategory,
    RobotsTxtObservation,
    ScopeDecision,
    ScopeRuleType,
    SitemapObservation,
    SitemapUrl,
)
from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.robots import RobotsProcessor
from reconx.core.crawler.sitemap import SitemapProcessor
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.crawler.service import CrawlService, crawl_service

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# 1. URL Normalization Tests
# ---------------------------------------------------------------------------

def test_url_normalizer_scheme_and_ports():
    # Scheme uppercase -> lowercase, default ports stripped
    assert UrlNormalizer.normalize("HTTP://EXAMPLE.COM:80/path") == "http://example.com/path"
    assert UrlNormalizer.normalize("HTTPS://EXAMPLE.COM:443/path") == "https://example.com/path"
    # Non-default ports preserved
    assert UrlNormalizer.normalize("http://example.com:8080/path") == "http://example.com:8080/path"
    assert UrlNormalizer.normalize("https://example.com:8443/path") == "https://example.com:8443/path"


def test_url_normalizer_dot_segments():
    # Resolving . and .. dot segments
    assert UrlNormalizer.normalize("https://example.com/a/b/../c") == "https://example.com/a/c"
    assert UrlNormalizer.normalize("https://example.com/a/./b/./c") == "https://example.com/a/b/c"
    assert UrlNormalizer.normalize("https://example.com/a/b/../../") == "https://example.com/"


def test_url_normalizer_trailing_slash_and_multislash():
    assert UrlNormalizer.normalize("https://example.com//a///b//") == "https://example.com/a/b/"
    assert UrlNormalizer.normalize("https://example.com") == "https://example.com/"


def test_url_normalizer_query_policies():
    url = "https://example.com/search?utm_source=twitter&q=test&utm_campaign=spring&page=2"
    
    # Strip tracking parameters and sort
    norm_strip = UrlNormalizer.normalize(url, query_policy=QueryHandlingPolicy.STRIP_TRACKING)
    assert norm_strip == "https://example.com/search?page=2&q=test"
    
    # Preserve all query parameters
    norm_preserve = UrlNormalizer.normalize(url, query_policy=QueryHandlingPolicy.PRESERVE)
    assert "utm_source=twitter" in norm_preserve
    assert "q=test" in norm_preserve
    
    # Ignore all query parameters
    norm_ignore = UrlNormalizer.normalize(url, query_policy=QueryHandlingPolicy.IGNORE_ALL)
    assert norm_ignore == "https://example.com/search"


def test_url_normalizer_relative_and_protocol_relative():
    base = "https://example.com/app/index.html"
    assert UrlNormalizer.normalize("/about", base_url=base) == "https://example.com/about"
    assert UrlNormalizer.normalize("../contact", base_url=base) == "https://example.com/contact"
    assert UrlNormalizer.normalize("assets/logo.png", base_url=base) == "https://example.com/app/assets/logo.png"
    assert UrlNormalizer.normalize("//cdn.example.com/lib.js", base_url=base) == "https://cdn.example.com/lib.js"


def test_url_normalizer_fragments_and_unsupported_schemes():
    assert UrlNormalizer.normalize("https://example.com/page#section-1") == "https://example.com/page"
    # Unsupported schemes return empty string
    assert UrlNormalizer.normalize("mailto:admin@example.com") == ""
    assert UrlNormalizer.normalize("javascript:void(0)") == ""
    assert UrlNormalizer.normalize("tel:+123456789") == ""


# ---------------------------------------------------------------------------
# 2. Scope & Anti-SSRF Validation Tests
# ---------------------------------------------------------------------------

def test_scope_validator_exact_hostname():
    cfg = CrawlConfig(target="https://example.com", scope_type=ScopeRuleType.EXACT_HOSTNAME)
    validator = ScopeValidator(cfg)

    in_scope, dec = validator.evaluate("https://example.com/about")
    assert in_scope is True
    assert dec == ScopeDecision.SAME_HOSTNAME

    in_scope, dec = validator.evaluate("https://sub.example.com/about")
    assert in_scope is False
    assert dec == ScopeDecision.OUT_OF_SCOPE

    in_scope, dec = validator.evaluate("https://otherdomain.com/page")
    assert in_scope is False
    assert dec == ScopeDecision.OUT_OF_SCOPE


def test_scope_validator_subdomains():
    cfg = CrawlConfig(target="https://example.com", scope_type=ScopeRuleType.DOMAIN_AND_APPROVED_SUBDOMAINS)
    validator = ScopeValidator(cfg)

    in_scope, dec = validator.evaluate("https://example.com/page")
    assert in_scope is True
    assert dec == ScopeDecision.SAME_HOSTNAME

    in_scope, dec = validator.evaluate("https://api.example.com/v1")
    assert in_scope is True
    assert dec == ScopeDecision.APPROVED_SUBDOMAIN

    in_scope, dec = validator.evaluate("https://attacker.com/evil")
    assert in_scope is False
    assert dec == ScopeDecision.EXTERNAL_DOMAIN


def test_scope_validator_anti_ssrf():
    cfg = CrawlConfig(target="https://example.com", allow_private=False)
    validator = ScopeValidator(cfg)

    # Loopback
    in_scope, dec = validator.evaluate("http://127.0.0.1/admin")
    assert in_scope is False
    assert dec == ScopeDecision.PRIVATE_ADDRESS

    # Cloud metadata
    in_scope, dec = validator.evaluate("http://169.254.169.254/latest/meta-data/")
    assert in_scope is False
    assert dec == ScopeDecision.PRIVATE_ADDRESS

    # RFC 1918 private
    in_scope, dec = validator.evaluate("http://10.0.0.1/internal")
    assert in_scope is False
    assert dec == ScopeDecision.PRIVATE_ADDRESS

    # Override allow_private
    cfg_allow = CrawlConfig(target="http://127.0.0.1:8080", allow_private=True)
    validator_allow = ScopeValidator(cfg_allow)
    in_scope, dec = validator_allow.evaluate("http://127.0.0.1:8080/dashboard")
    assert in_scope is True


# ---------------------------------------------------------------------------
# 3. HTML Link & Reference Extraction Tests
# ---------------------------------------------------------------------------

def test_html_link_extractor_comprehensive():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Page</title>
        <link rel="canonical" href="https://example.com/canonical-page">
        <link rel="stylesheet" href="/css/style.css">
        <script src="/js/app.js"></script>
    </head>
    <body>
        <a href="/about">About Us</a>
        <a href="https://external.com/partner">Partner</a>
        <img src="/img/logo.png" alt="Company Logo">
        <iframe src="/embedded/frame.html"></iframe>
        <form action="/login" method="POST">
            <input type="text" name="user">
        </form>
    </body>
    </html>
    """
    cfg = CrawlConfig(target="https://example.com")
    validator = ScopeValidator(cfg)
    extractor = HtmlLinkExtractor(validator)

    links, base = extractor.extract_links(html, "https://example.com/index.html")

    types = {l.link_type for l in links}
    assert LinkType.CANONICAL in types
    assert LinkType.LINK_TAG in types
    assert LinkType.SCRIPT_SRC in types
    assert LinkType.ANCHOR in types
    assert LinkType.IMG_SRC in types
    assert LinkType.IFRAME_SRC in types
    assert LinkType.FORM_ACTION in types

    # Internal vs external link verification
    ext = [l for l in links if not l.is_internal]
    assert len(ext) >= 1
    assert any("external.com" in l.normalized_target_url for l in ext)


# ---------------------------------------------------------------------------
# 4. Form Metadata Extraction Tests
# ---------------------------------------------------------------------------

def test_form_metadata_extraction():
    html = """
    <html><body>
        <form id="loginForm" action="/auth/login" method="POST">
            <input type="hidden" name="csrf_token" value="secret_token_123">
            <input type="text" name="username" required>
            <input type="password" name="password" required>
            <select name="role"><option>Admin</option></select>
            <textarea name="comments"></textarea>
            <button type="submit">Sign In</button>
        </form>
        <form action="/upload" method="POST" enctype="multipart/form-data">
            <input type="file" name="doc" required>
        </form>
    </body></html>
    """
    forms = FormMetadataExtractor.extract_forms(html, "https://example.com/login")
    assert len(forms) == 2

    f1 = forms[0]
    assert f1.method == "POST"
    assert f1.normalized_action == "https://example.com/auth/login"
    assert f1.has_hidden is True
    assert f1.has_file is False
    assert len(f1.inputs) == 3
    assert len(f1.selects) == 1
    assert len(f1.textareas) == 1

    f2 = forms[1]
    assert f2.has_file is True


# ---------------------------------------------------------------------------
# 5. Resource Classification Tests
# ---------------------------------------------------------------------------

def test_resource_classifier():
    # MIME header classification
    assert ResourceClassifier.classify("https://example.com/", content_type="text/html; charset=utf-8") == ResourceCategory.HTML_PAGE
    assert ResourceClassifier.classify("https://example.com/bundle", content_type="application/javascript") == ResourceCategory.STATIC_JAVASCRIPT
    assert ResourceClassifier.classify("https://example.com/theme", content_type="text/css") == ResourceCategory.STATIC_CSS
    assert ResourceClassifier.classify("https://example.com/report", content_type="application/pdf") == ResourceCategory.DOCUMENT_PDF

    # URL extension classification
    assert ResourceClassifier.classify("https://example.com/image.png") == ResourceCategory.STATIC_IMAGE
    assert ResourceClassifier.classify("https://example.com/font.woff2") == ResourceCategory.STATIC_FONT
    assert ResourceClassifier.classify("https://example.com/data.json") == ResourceCategory.DOCUMENT_JSON
    assert ResourceClassifier.classify("https://example.com/archive.zip") == ResourceCategory.DOCUMENT_ARCHIVE
    assert ResourceClassifier.classify("https://example.com/app.js.map") == ResourceCategory.APPLICATION_SOURCE_MAP

    # API Route pattern
    assert ResourceClassifier.classify("https://example.com/api/v1/users") == ResourceCategory.APPLICATION_API
    assert ResourceClassifier.classify("https://example.com/graphql") == ResourceCategory.APPLICATION_API


# ---------------------------------------------------------------------------
# 6. Robots.txt Processor Tests
# ---------------------------------------------------------------------------

def test_robots_processor():
    content = """
    User-agent: *
    Disallow: /admin/
    Disallow: /private/
    Allow: /admin/public/
    Crawl-delay: 5

    User-agent: Googlebot
    Disallow: /temp/

    Sitemap: https://example.com/sitemap.xml
    Sitemap: https://example.com/sitemap2.xml
    """
    obs = RobotsProcessor.parse(content, "https://example.com/robots.txt", 200)

    assert obs.status_code == 200
    assert len(obs.sitemaps) == 2
    assert obs.crawl_delay == 5.0
    assert "*" in obs.user_agents
    assert "googlebot" in obs.user_agents

    # Check permission rules
    assert RobotsProcessor.is_allowed(obs, "ReconX-Crawler", "/public/index.html") is True
    assert RobotsProcessor.is_allowed(obs, "ReconX-Crawler", "/admin/settings") is False
    assert RobotsProcessor.is_allowed(obs, "ReconX-Crawler", "/admin/public/view") is True


# ---------------------------------------------------------------------------
# 7. Sitemap Processor Tests
# ---------------------------------------------------------------------------

def test_sitemap_processor_xml_and_index():
    # URL set
    sitemap_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <url>
            <loc>https://example.com/page1</loc>
            <lastmod>2026-01-01</lastmod>
            <priority>0.8</priority>
        </url>
        <url>
            <loc>https://example.com/page2</loc>
        </url>
    </urlset>
    """
    obs = SitemapProcessor.parse_sitemap(sitemap_xml, "https://example.com/sitemap.xml", 200)
    assert obs.is_index is False
    assert len(obs.urls) == 2
    assert obs.urls[0].loc == "https://example.com/page1"
    assert obs.urls[0].priority == 0.8

    # Sitemap index
    index_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <sitemap>
            <loc>https://example.com/post-sitemap.xml</loc>
        </sitemap>
    </sitemapindex>
    """
    obs_index = SitemapProcessor.parse_sitemap(index_xml, "https://example.com/sitemap.xml", 200)
    assert obs_index.is_index is True
    assert len(obs_index.sub_sitemaps) == 1
    assert obs_index.sub_sitemaps[0] == "https://example.com/post-sitemap.xml"


def test_sitemap_processor_gzip():
    content = b"""<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <url><loc>https://example.com/gz-page</loc></url>
    </urlset>"""
    gz_bytes = gzip.compress(content)

    obs = SitemapProcessor.parse_sitemap(gz_bytes, "https://example.com/sitemap.xml.gz", 200)
    assert len(obs.urls) == 1
    assert obs.urls[0].loc == "https://example.com/gz-page"


# ---------------------------------------------------------------------------
# 8. URL Frontier & Deduplicator Tests
# ---------------------------------------------------------------------------

def test_url_frontier_budget_and_strategy():
    cfg = CrawlConfig(
        target="https://example.com",
        max_depth=2,
        max_urls=3,
        strategy=CrawlStrategy.BREADTH_FIRST,
    )
    frontier = UrlFrontier(cfg)

    # Enqueue seed
    item1 = frontier.add("https://example.com/1", depth=0)
    assert item1 is not None

    item2 = frontier.add("https://example.com/2", depth=1)
    assert item2 is not None

    item3 = frontier.add("https://example.com/3", depth=2)
    assert item3 is not None

    # Exceeds max_urls budget
    item4 = frontier.add("https://example.com/4", depth=1)
    assert item4 is None

    # Retrieve items FIFO
    next_item = frontier.get_next()
    assert next_item.url == "https://example.com/1"
    frontier.mark_completed(next_item)


def test_url_deduplicator_provenance():
    dedup = UrlDeduplicator()
    # First discovery
    is_new = dedup.register("https://example.com/page", parent_url="https://example.com/home", source="html", element="a")
    assert is_new is True

    # Duplicate discovery from different parent
    is_new_dup = dedup.register("https://example.com/page", parent_url="https://example.com/sitemap", source="sitemap")
    assert is_new_dup is False

    # Verify provenance retains both discovery paths
    prov = dedup.get_provenance("https://example.com/page")
    assert len(prov) == 2
    assert prov[0]["parent_url"] == "https://example.com/home"
    assert prov[1]["source"] == "sitemap"


# ---------------------------------------------------------------------------
# 9. Crawl History Comparison Tests
# ---------------------------------------------------------------------------

def test_crawl_history_comparison():
    res_a = [
        DiscoveredResource(
            resource_id="1", url="https://example.com/", normalized_url="https://example.com/",
            status_code=200, category=ResourceCategory.HTML_PAGE,
        ),
        DiscoveredResource(
            resource_id="2", url="https://example.com/old", normalized_url="https://example.com/old",
            status_code=200, category=ResourceCategory.HTML_PAGE,
        ),
    ]
    res_b = [
        DiscoveredResource(
            resource_id="1", url="https://example.com/", normalized_url="https://example.com/",
            status_code=200, category=ResourceCategory.HTML_PAGE,
        ),
        DiscoveredResource(
            resource_id="3", url="https://example.com/new", normalized_url="https://example.com/new",
            status_code=200, category=ResourceCategory.HTML_PAGE,
        ),
    ]

    comp = CrawlHistoryEngine.compare_sessions("sess_a", "sess_b", "example.com", res_a, res_b)
    assert comp.new_urls == ["https://example.com/new"]
    assert comp.removed_urls == ["https://example.com/old"]
    assert comp.retained_urls == ["https://example.com/"]


# ---------------------------------------------------------------------------
# 10. Crawler Engine Execution & Mock Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_crawler_engine_mock_run():
    cfg = CrawlConfig(
        target="https://mock-test.reconx.local",
        max_depth=2,
        max_urls=10,
        parse_robots=False,
        parse_sitemaps=False,
        collect_forms=True,
    )
    engine = CrawlerEngine(cfg)

    html_root = """
    <html><body>
        <h1>Welcome</h1>
        <a href="/subpage">Subpage</a>
        <form action="/search" method="GET">
            <input type="text" name="q">
        </form>
    </body></html>
    """
    html_sub = """
    <html><body>
        <h1>Subpage</h1>
        <a href="https://external.com/partner">External</a>
    </body></html>
    """

    mock_responses = {
        "https://mock-test.reconx.local/": (200, {"content-type": "text/html"}, html_root.encode()),
        "https://mock-test.reconx.local/subpage": (200, {"content-type": "text/html"}, html_sub.encode()),
    }

    async def fake_fetch(client, url, method="GET"):
        norm = UrlNormalizer.normalize(url)
        if norm in mock_responses:
            st, hd, bd = mock_responses[norm]
            return st, hd, bd, norm, 15.0
        return 404, {}, b"", norm, 10.0

    with patch.object(engine, "_fetch", side_effect=fake_fetch):
        session, resources, links, forms, robots, sitemaps = await engine.crawl()

        assert session.status == "completed"
        assert session.urls_processed == 3
        assert len(forms) == 1
        assert forms[0].normalized_action == "https://mock-test.reconx.local/search"
        assert len(links) >= 2


# ---------------------------------------------------------------------------
# 11. Crawl Service & Profiles Tests
# ---------------------------------------------------------------------------

def test_crawl_service_profiles_and_exports():
    profiles = crawl_service.get_profiles()
    assert "minimal_metadata" in profiles
    assert "standard_discovery" in profiles
    assert "deep_site_crawl" in profiles

    cfg = crawl_service.create_config_from_profile("https://example.com", "minimal_metadata")
    assert cfg.max_depth == 1
    assert cfg.max_urls == 25


# ---------------------------------------------------------------------------
# 12. CLI Integration Tests
# ---------------------------------------------------------------------------

def test_cli_profiles():
    res = runner.invoke(crawl_cli_app, ["profiles"])
    assert res.exit_code == 0
    assert "minimal_metadata" in res.output
    assert "Discovery Crawl" in res.output or "standard_discov" in res.output


def test_cli_start_mocked():
    fake_session = CrawlSession(
        session_id="crawl_test123",
        target="https://example.com",
        config=CrawlConfig(target="https://example.com"),
        status="completed",
        urls_discovered=10,
        urls_processed=10,
    )
    with patch.object(crawl_service, "execute_crawl", new=AsyncMock(return_value=fake_session)):
        res = runner.invoke(crawl_cli_app, ["start", "https://example.com", "--max-urls", "5"])
        assert res.exit_code == 0
        assert "crawl_test123" in res.output or "Crawl Summary" in res.output


# ---------------------------------------------------------------------------
# 13. REST API Router Tests
# ---------------------------------------------------------------------------

def test_api_profiles_endpoint():
    resp = client.get("/api/v1/crawl/profiles")
    assert resp.status_code == 200
    data = resp.json()
    assert "standard_discovery" in data


def test_api_start_mocked():
    fake_session = CrawlSession(
        session_id="crawl_api_test",
        target="https://example.com",
        config=CrawlConfig(target="https://example.com"),
        status="completed",
        urls_discovered=5,
        urls_processed=5,
    )
    with patch.object(crawl_service, "execute_crawl", new=AsyncMock(return_value=fake_session)):
        resp = client.post("/api/v1/crawl/start", json={"target": "https://example.com", "max_depth": 2})
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"] == "crawl_api_test"
        assert data["status"] == "completed"


# ---------------------------------------------------------------------------
# 14. Dashboard V2 Layout Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance():
    with open("src/reconx/dashboard/reconx-dashboard-v2.html", "r", encoding="utf-8") as f:
        html = f.read()

    # TopNav tabs
    assert "switchTab(this,'recon')" in html
    assert "switchTab(this,'subdomain')" in html
    assert "switchTab(this,'fuzzing')" in html
    assert "switchTab(this,'exposure')" in html
    assert "switchTab(this,'web')" in html
    assert "switchTab(this,'cloud')" in html
    assert "topnav-tab-intel" in html

    # Right Cockpit view tabs
    assert "terminal" in html
    assert "subdomains" in html
    assert "fuzzing" in html
    assert "findings" in html
    assert "history" in html
    assert "graph" in html

    # Universal tool container
    assert "categoryToolsContainer" in html or "renderToolsForCategory" in html
