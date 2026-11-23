"""Unit and Integration Tests for ReconX Stage 31: Web Asset Intelligence Subsystem.

Tests asset discovery, URL normalization, classification, MIME/magic byte inspection,
metadata extraction, JavaScript/CSS dependency mapping, third-party library identification,
fingerprinting, duplicate detection, CDN correlation, historical comparison,
topology graph projection, parameter catalogue, CLI commands, REST API endpoints,
anti-SSRF safety, and Dashboard V2 structural invariance.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.assets.cdn import CdnHostingCorrelator
from reconx.core.assets.classifier import AssetClassifier, MimeSignatureInspector
from reconx.core.assets.comparison import AssetChangeDetector
from reconx.core.assets.css import CssAssetAnalyzer
from reconx.core.assets.fingerprint import AssetFingerprintManager
from reconx.core.assets.graph import AssetGraphAdapter
from reconx.core.assets.javascript import JavaScriptAssetAnalyzer
from reconx.core.assets.libraries import ThirdPartyLibraryIdentifier
from reconx.core.assets.metadata import AssetMetadataExtractor
from reconx.core.assets.models import (
    AssetCategory,
    AssetChangeType,
    AssetClassification,
    AssetDependency,
    AssetDiscoveryConfig,
    AssetHostingRelationship,
    AssetIntelligenceSession,
    AssetLibraryIdentification,
    AssetObservation,
    AssetRelationshipType,
    AssetSubtype,
    HostingRelationshipType,
    ProvenanceType,
    WebAsset,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer
from reconx.core.assets.catalogue import get_stage31_asset_catalogue
from reconx.core.assets.service import (
    AssetIntelligenceService,
    asset_intelligence_service,
)


# ---------------------------------------------------------------------------
# 1. Enums and Models Tests
# ---------------------------------------------------------------------------

def test_stage31_enums_and_models():
    assert AssetCategory.JAVASCRIPT.value == "javascript"
    assert AssetCategory.CSS.value == "css"
    assert AssetCategory.IMAGE.value == "image"
    assert AssetCategory.FONT.value == "font"
    assert AssetCategory.DOCUMENT.value == "document"

    assert AssetSubtype.ES_MODULE.value == "es_module"
    assert AssetSubtype.MINIFIED_JS.value == "minified_js"
    assert AssetSubtype.WOFF2.value == "woff2"
    assert AssetSubtype.PNG.value == "png"

    assert HostingRelationshipType.FIRST_PARTY.value == "first_party"
    assert HostingRelationshipType.CDN_HOSTED.value == "cdn_hosted"
    assert HostingRelationshipType.THIRD_PARTY.value == "third_party"

    assert AssetChangeType.NEW_ASSET.value == "new_asset"
    assert AssetChangeType.HASH_CHANGED.value == "hash_changed"
    assert AssetChangeType.HISTORICAL_ONLY.value == "historical_only"

    asset = WebAsset(
        asset_id="test1234",
        url="https://example.com/static/bundle.min.js",
        normalized_url="https://example.com/static/bundle.min.js",
        origin="https://example.com",
        hostname="example.com",
        path="/static/bundle.min.js",
        extension=".min.js",
        category=AssetCategory.JAVASCRIPT,
        subtype=AssetSubtype.MINIFIED_JS,
        mime_type="application/javascript",
        content_length=1024,
        hash_sha256="abc123def456",
    )
    assert asset.asset_id == "test1234"
    assert asset.category == AssetCategory.JAVASCRIPT
    assert asset.extension == ".min.js"


# ---------------------------------------------------------------------------
# 2. Asset Identity & URL Normalization Tests
# ---------------------------------------------------------------------------

def test_asset_identity_normalizer():
    # Protocol-relative URL
    norm1 = AssetIdentityNormalizer.normalize_url("//cdn.example.com/app.js", "https://example.com/page")
    assert norm1 == "https://cdn.example.com/app.js"

    # Relative path resolution
    norm2 = AssetIdentityNormalizer.normalize_url("../scripts/main.js", "https://example.com/assets/css/style.css")
    assert norm2 == "https://example.com/assets/scripts/main.js"

    # Default port stripping
    norm3 = AssetIdentityNormalizer.normalize_url("https://example.com:443/logo.png")
    assert norm3 == "https://example.com/logo.png"

    norm4 = AssetIdentityNormalizer.normalize_url("http://example.com:80/logo.png")
    assert norm4 == "http://example.com/logo.png"

    # Dot segment and fragment removal
    norm5 = AssetIdentityNormalizer.normalize_url("https://example.com/a/b/../c/./d.js#section")
    assert norm5 == "https://example.com/a/c/d.js"

    # Query sorting
    norm6 = AssetIdentityNormalizer.normalize_url("https://example.com/script.js?z=1&a=2")
    assert norm6 == "https://example.com/script.js?a=2&z=1"

    # Canonical URL cache-buster stripping
    canon = AssetIdentityNormalizer.get_canonical_url("https://example.com/app.js?v=2.1.0&auth=yes&ts=12345")
    assert canon == "https://example.com/app.js?auth=yes"

    # Extension extraction
    assert AssetIdentityNormalizer.extract_extension("https://example.com/app.min.js?v=1") == ".min.js"
    assert AssetIdentityNormalizer.extract_extension("/images/hero.webp") == ".webp"


# ---------------------------------------------------------------------------
# 3. MIME Signature & Magic Bytes Tests
# ---------------------------------------------------------------------------

def test_mime_signature_inspector():
    png_magic = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    res = MimeSignatureInspector.identify_magic_bytes(png_magic)
    assert res is not None
    assert res[0] == AssetCategory.IMAGE
    assert res[1] == AssetSubtype.PNG
    assert res[2] == "image/png"

    pdf_magic = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"
    res_pdf = MimeSignatureInspector.identify_magic_bytes(pdf_magic)
    assert res_pdf is not None
    assert res_pdf[0] == AssetCategory.DOCUMENT
    assert res_pdf[1] == AssetSubtype.PDF

    woff2_magic = b"wOF2\x00\x01\x00\x00"
    res_woff2 = MimeSignatureInspector.identify_magic_bytes(woff2_magic)
    assert res_woff2 is not None
    assert res_woff2[0] == AssetCategory.FONT
    assert res_woff2[1] == AssetSubtype.WOFF2

    wasm_magic = b"\x00asm\x01\x00\x00\x00"
    res_wasm = MimeSignatureInspector.identify_magic_bytes(wasm_magic)
    assert res_wasm is not None
    assert res_wasm[0] == AssetCategory.WASM
    assert res_wasm[1] == AssetSubtype.WASM


# ---------------------------------------------------------------------------
# 4. Asset Classifier Tests
# ---------------------------------------------------------------------------

def test_asset_classifier():
    # Extension and MIME agreement
    cls1 = AssetClassifier.classify("https://example.com/styles/main.css", "text/css")
    assert cls1.category == AssetCategory.CSS
    assert cls1.subtype == AssetSubtype.STYLESHEET
    assert cls1.confidence >= 0.90
    assert len(cls1.format_conflicts) == 0

    # Extension and MIME conflict
    cls2 = AssetClassifier.classify("https://example.com/bundle.js", "image/png")
    assert cls2.category == AssetCategory.JAVASCRIPT
    assert len(cls2.format_conflicts) > 0
    assert cls2.confidence < 0.90

    # Magic byte confirmation overrides header
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00"
    cls3 = AssetClassifier.classify("https://example.com/avatar", "text/html", sample_bytes=png_bytes)
    assert cls3.category == AssetCategory.IMAGE
    assert cls3.subtype == AssetSubtype.PNG
    assert len(cls3.format_conflicts) > 0  # Conflicting text/html noted


# ---------------------------------------------------------------------------
# 5. Metadata Extraction Tests
# ---------------------------------------------------------------------------

def test_metadata_extraction():
    js_code = """
    /*! jQuery v3.6.0 */
    import { something } from './module.js';
    export const test = 123;
    const worker = new Worker('/workers/worker.js');
    console.log("hello");
    //# sourceMappingURL=app.js.map
    """
    js_meta = AssetMetadataExtractor.extract_js_metadata(js_code)
    assert js_meta["has_es_modules"] is True
    assert js_meta["has_web_worker"] is True
    assert js_meta["source_map_url"] == "app.js.map"

    css_code = """
    @import url("fonts.css");
    @import 'theme.css';
    @media (max-width: 600px) { body { font-size: 14px; } }
    .btn-primary { background: url('/img/btn.png'); }
    @font-face { src: url('/fonts/custom.woff2'); }
    """
    css_meta = AssetMetadataExtractor.extract_css_metadata(css_code)
    assert "fonts.css" in css_meta["imports"]
    assert "theme.css" in css_meta["imports"]
    assert "/fonts/custom.woff2" in css_meta["font_references"]
    assert "/img/btn.png" in css_meta["image_references"]
    assert css_meta["media_queries_count"] == 1
    assert css_meta["css_framework"] == "Bootstrap"

    # Image dimensions extraction for PNG (8x8 test PNG)
    # 8x8 px = \x00\x00\x00\x08 \x00\x00\x00\x08
    png_header = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x10\x00\x00\x00\x20\x08\x06"
    img_meta = AssetMetadataExtractor.extract_image_dimensions(png_header)
    assert img_meta["format"] == "PNG"
    assert img_meta["width"] == 16
    assert img_meta["height"] == 32


# ---------------------------------------------------------------------------
# 6. JavaScript Asset Analyzer Tests
# ---------------------------------------------------------------------------

def test_javascript_asset_analyzer():
    js_source = """
    const chunkA = import('./chunks/pageA.chunk.js');
    const worker = new Worker('/workers/worker.js');
    navigator.serviceWorker.register('/sw.js');
    const modules = ["vendor.bundle.js", "common.chunk.js"];
    """
    deps = JavaScriptAssetAnalyzer.extract_dependencies(js_source, "https://example.com/static/app.js")
    urls = [d.target_url for d in deps]
    assert "https://example.com/static/chunks/pageA.chunk.js" in urls
    assert "https://example.com/workers/worker.js" in urls
    assert "https://example.com/sw.js" in urls
    assert any(d.relationship_type == AssetRelationshipType.REFERENCES_CHUNK for d in deps)


# ---------------------------------------------------------------------------
# 7. CSS Asset Analyzer Tests
# ---------------------------------------------------------------------------

def test_css_asset_analyzer():
    css_source = """
    @import url("/css/base.css");
    @font-face {
        font-family: 'OpenSans';
        src: url('/fonts/opensans.woff2') format('woff2');
    }
    .hero {
        background-image: url('../images/banner.webp');
    }
    """
    deps = CssAssetAnalyzer.extract_dependencies(css_source, "https://example.com/css/main.css")
    target_urls = [d.target_url for d in deps]
    assert "https://example.com/css/base.css" in target_urls
    assert "https://example.com/fonts/opensans.woff2" in target_urls
    assert "https://example.com/images/banner.webp" in target_urls

    font_deps = [d for d in deps if d.relationship_type == AssetRelationshipType.REFERENCES_FONT]
    assert len(font_deps) == 1
    assert font_deps[0].target_url == "https://example.com/fonts/opensans.woff2"


# ---------------------------------------------------------------------------
# 8. Third-Party Library Identifier Tests
# ---------------------------------------------------------------------------

def test_third_party_library_identifier():
    js_code = """
    /*! jQuery v3.6.0 | (c) OpenJS Foundation and other contributors | jquery.org/license */
    (function( window, factory ) {
        window.jQuery = window.$ = factory();
    })(window, function() {});
    """
    libs = ThirdPartyLibraryIdentifier.identify_libraries("asset_1", "https://example.com/js/jquery.min.js", js_code)
    assert len(libs) >= 1
    jquery_lib = next((l for l in libs if l.name == "jQuery"), None)
    assert jquery_lib is not None
    assert jquery_lib.version == "3.6.0"
    assert jquery_lib.confidence >= 0.95

    # React URL detection
    libs2 = ThirdPartyLibraryIdentifier.identify_libraries("asset_2", "https://cdn.jsdelivr.net/npm/react@18.2.0/umd/react.production.min.js", "")
    react_lib = next((l for l in libs2 if l.name == "React"), None)
    assert react_lib is not None
    assert react_lib.version == "18.2.0"


# ---------------------------------------------------------------------------
# 9. Asset Fingerprinting & Duplicates Tests
# ---------------------------------------------------------------------------

def test_asset_fingerprint_and_duplicates():
    content = b"console.log('unique content');"
    fp = AssetFingerprintManager.compute_fingerprint(content, {"etag": '"abc"', "last-modified": "Wed, 21 Nov 2026"})
    assert fp.sha256 is not None
    assert fp.file_size == len(content)
    assert fp.etag == '"abc"'

    # Duplicate detection
    a1 = WebAsset(
        asset_id="1", url="https://example.com/a.js", normalized_url="https://example.com/a.js",
        origin="https://example.com", hostname="example.com", path="/a.js", extension=".js",
        hash_sha256="same_hash_123", referencing_pages=["https://example.com/page1"]
    )
    a2 = WebAsset(
        asset_id="2", url="https://cdn.example.com/a.js", normalized_url="https://cdn.example.com/a.js",
        origin="https://cdn.example.com", hostname="cdn.example.com", path="/a.js", extension=".js",
        hash_sha256="same_hash_123", referencing_pages=["https://example.com/page2"]
    )
    a3 = WebAsset(
        asset_id="3", url="https://example.com/b.js", normalized_url="https://example.com/b.js",
        origin="https://example.com", hostname="example.com", path="/b.js", extension=".js",
        hash_sha256="different_hash_456", referencing_pages=["https://example.com/page1", "https://example.com/page2"]
    )

    dups = AssetFingerprintManager.find_exact_duplicates([a1, a2, a3])
    assert "same_hash_123" in dups
    assert len(dups["same_hash_123"]) == 2

    shared = AssetFingerprintManager.find_shared_assets([a1, a2, a3])
    assert a3.url in shared
    assert len(shared[a3.url]) == 2


# ---------------------------------------------------------------------------
# 10. CDN & Hosting Correlation Tests
# ---------------------------------------------------------------------------

def test_cdn_hosting_correlator():
    # Cloudflare CDN URL
    h1 = CdnHostingCorrelator.correlate_hosting("a1", "https://cdnjs.cloudflare.com/ajax/libs/react/18.2.0/react.min.js", "target.com")
    assert h1.hosting_type == HostingRelationshipType.CDN_HOSTED
    assert h1.cdn_provider == "Cloudflare"

    # CloudFront response header
    h2 = CdnHostingCorrelator.correlate_hosting(
        "a2", "https://assets.target.com/banner.png", "target.com",
        headers={"x-amz-cf-id": "XYZ123"}
    )
    assert h2.hosting_type == HostingRelationshipType.CDN_HOSTED
    assert h2.cdn_provider == "AWS CloudFront"

    # First party host without CDN
    h3 = CdnHostingCorrelator.correlate_hosting("a3", "https://app.target.com/bundle.js", "target.com")
    assert h3.hosting_type == HostingRelationshipType.FIRST_PARTY

    # Third party external host
    h4 = CdnHostingCorrelator.correlate_hosting("a4", "https://fonts.googleapis.com/css?family=Roboto", "target.com")
    assert h4.hosting_type == HostingRelationshipType.THIRD_PARTY


# ---------------------------------------------------------------------------
# 11. Asset Change Detector & Historical Comparison Tests
# ---------------------------------------------------------------------------

def test_asset_change_detector():
    a1 = WebAsset(
        asset_id="1", url="https://example.com/app.js", normalized_url="https://example.com/app.js",
        origin="https://example.com", hostname="example.com", path="/app.js", extension=".js",
        hash_sha256="hash_v1", content_length=1000
    )
    historical_urls = ["https://example.com/app.js", "https://example.com/legacy.js"]

    changes = AssetChangeDetector.compare_against_historical([a1], historical_urls)
    chg_types = {c.change_type for c in changes}
    assert AssetChangeType.PREVIOUSLY_OBSERVED in chg_types
    assert AssetChangeType.HISTORICAL_ONLY in chg_types

    # Snapshot delta comparison
    a1_updated = WebAsset(
        asset_id="1", url="https://example.com/app.js", normalized_url="https://example.com/app.js",
        origin="https://example.com", hostname="example.com", path="/app.js", extension=".js",
        hash_sha256="hash_v2", content_length=1200
    )
    diff = AssetChangeDetector.compare_snapshots([a1_updated], [a1])
    assert len(diff) == 1
    assert diff[0].change_type == AssetChangeType.HASH_CHANGED


# ---------------------------------------------------------------------------
# 12. Asset Graph Adapter Tests
# ---------------------------------------------------------------------------

def test_asset_graph_adapter():
    a1 = WebAsset(
        asset_id="a1", url="https://example.com/app.js", normalized_url="https://example.com/app.js",
        origin="https://example.com", hostname="example.com", path="/app.js", extension=".js",
        category=AssetCategory.JAVASCRIPT, subtype=AssetSubtype.BUNDLED_JS, hash_sha256="abc"
    )
    lib = AssetLibraryIdentification(
        identification_id="lib1", asset_id="a1", name="React", version="18.2.0"
    )
    hosting = AssetHostingRelationship(
        asset_id="a1", hostname="example.com", cdn_provider="Cloudflare", hosting_type=HostingRelationshipType.CDN_HOSTED
    )
    dep = AssetDependency(
        dependency_id="dep1", source_url="https://example.com/app.js", target_url="https://example.com/chunk.js",
        relationship_type=AssetRelationshipType.REFERENCES_CHUNK
    )

    nodes, edges = AssetGraphAdapter.project_to_topology("https://example.com", [a1], [dep], [lib], [hosting])
    node_types = {n.entity_type for n in nodes}
    assert "APPLICATION_ROOT" in node_types
    assert "WEB_ASSET" in node_types
    assert "CDN_PROVIDER" in node_types
    assert "THIRD_PARTY_LIBRARY" in node_types
    assert len(edges) >= 3


# ---------------------------------------------------------------------------
# 13. Parameter Catalogue Tests
# ---------------------------------------------------------------------------

def test_stage31_catalogue():
    catalogue = get_stage31_asset_catalogue()
    assert "reconx_native_asset_engine" in catalogue
    assert "katana" in catalogue

    native_schema = catalogue["reconx_native_asset_engine"]
    assert native_schema.total_parameters >= 15
    assert native_schema.boolean_count >= 8

    katana_schema = catalogue["katana"]
    assert katana_schema.total_parameters >= 7
    assert katana_schema.boolean_count >= 1


# ---------------------------------------------------------------------------
# 14. Asset Intelligence Service Mocked Ingestion Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_asset_intelligence_service_mocked():
    service = AssetIntelligenceService()
    config = AssetDiscoveryConfig(
        target="https://target.com",
        profile="comprehensive_asset_intelligence",
        include_libraries=True,
        include_cdn_correlation=True,
        include_historical=True,
    )

    mock_pages = [
        {
            "url": "https://target.com/index.html",
            "text": """
            <html>
                <head>
                    <link rel="stylesheet" href="/static/theme.css">
                    <script src="https://cdnjs.cloudflare.com/ajax/libs/react/18.2.0/react.production.min.js"></script>
                </head>
                <body>
                    <img src="/images/logo.png">
                </body>
            </html>
            """,
        }
    ]

    mock_js = {
        "scripts": [
            {
                "url": "https://target.com/static/app.js",
                "content": "/*! jQuery v3.6.0 */ import('./chunkA.js');",
            }
        ]
    }

    mock_historical = ["https://target.com/static/theme.css", "https://target.com/legacy.css"]

    session = await service.discover_assets(
        config=config,
        cross_stage_pages=mock_pages,
        cross_stage_js=mock_js,
        cross_stage_historical=mock_historical,
    )

    assert session.session_id.startswith("asset_sess_")
    assert len(session.assets) >= 3
    assert len(session.libraries) >= 1
    assert any(l.name == "jQuery" for l in session.libraries)

    # Export test
    json_out = service.export_session(session.session_id, "json")
    assert "target.com" in json_out

    csv_out = service.export_session(session.session_id, "csv")
    assert "Asset ID,URL,Category" in csv_out


# ---------------------------------------------------------------------------
# 15. CLI Commands Tests
# ---------------------------------------------------------------------------

def test_asset_cli():
    runner = CliRunner()

    # Profiles command
    res = runner.invoke(cli_app, ["asset", "profiles"])
    assert res.exit_code == 0
    assert "comprehensive_asset_intelligence" in res.output

    # Discover command
    res_disc = runner.invoke(cli_app, ["asset", "discover", "https://example.com", "--allow-private-ips"])
    assert res_disc.exit_code == 0
    assert "Asset Discovery Summary" in res_disc.output


# ---------------------------------------------------------------------------
# 16. REST API Tests
# ---------------------------------------------------------------------------

def test_asset_api():
    client = TestClient(fastapi_app)

    # GET /profiles
    resp = client.get("/api/v1/web-assets/profiles")
    assert resp.status_code == 200
    assert "comprehensive_asset_intelligence" in resp.json()

    # POST /discover
    payload = {
        "target": "https://example.com",
        "profile": "basic_asset_discovery",
        "allow_private_ips": True,
    }
    resp_disc = client.post("/api/v1/web-assets/discover", json=payload)
    assert resp_disc.status_code == 200
    sess_data = resp_disc.json()
    sess_id = sess_data["session_id"]
    assert sess_id.startswith("asset_sess_")

    # GET /sessions/{id}
    resp_sess = client.get(f"/api/v1/web-assets/sessions/{sess_id}")
    assert resp_sess.status_code == 200

    # GET /sessions/{id}/export
    resp_exp = client.get(f"/api/v1/web-assets/sessions/{sess_id}/export?format=json")
    assert resp_exp.status_code == 200
    assert "application/json" in resp_exp.headers["content-type"]


# ---------------------------------------------------------------------------
# 17. Security & Anti-SSRF Rejection Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_anti_ssrf_rejection():
    service = AssetIntelligenceService()

    # Loopback target rejection
    cfg_loopback = AssetDiscoveryConfig(target="http://127.0.0.1", allow_private_ips=False)
    with pytest.raises(ValueError, match="anti-SSRF policy rejected"):
        await service.discover_assets(cfg_loopback)

    # Cloud metadata target rejection
    cfg_cloud = AssetDiscoveryConfig(target="http://169.254.169.254", allow_private_ips=False)
    with pytest.raises(ValueError, match="anti-SSRF policy rejected"):
        await service.discover_assets(cfg_cloud)


# ---------------------------------------------------------------------------
# 18. Dashboard V2 Structural Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage31():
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
    assert 'id="categoryToolsContainer"' in html
