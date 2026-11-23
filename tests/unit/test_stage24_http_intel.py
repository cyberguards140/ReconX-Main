"""
Unit tests for ReconX Stage 24: HTTP Intelligence, Advanced Web Response Analysis & Web Technology Discovery.
Verifies target normalization, scope & anti-SSRF defenses, status classification, header analysis,
cookie parsing & redaction, content-type classification, body metadata extraction, technology fingerprinting,
HTTP execution engine, redirect tracing, response fingerprinting, response comparison, CLI commands, and REST API.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.http.classifier import HttpStatusClassifier, http_status_classifier
from reconx.core.http.content import ContentClassificationEngine, content_classification_engine
from reconx.core.http.engine import HttpExecutionEngine, http_execution_engine
from reconx.core.http.fingerprint import TechnologyFingerprintEngine, technology_fingerprint_engine
from reconx.core.http.headers import HeaderIntelligenceEngine, header_intelligence_engine
from reconx.core.http.history import HttpHistoryEngine, http_history_engine
from reconx.core.http.models import (
    ChangeConfidence,
    ContentTypeCategory,
    CookieMetadata,
    HttpMethod,
    HttpRequestConfig,
    HttpResponseObservation,
    HttpStatusClass,
    RedirectChain,
    ResponseCategory,
    TechnologyCategory,
    TechnologyObservation,
)
from reconx.core.http.security import HttpSecurityValidator, http_security_validator
from reconx.core.http.service import HttpIntelligenceService, http_intelligence_service

runner = CliRunner()
client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Target Normalization & Scope / Anti-SSRF Validation
# ---------------------------------------------------------------------------


class TestHttpSecurityAndNormalization:
    """Verifies target normalization, scheme enforcement, header injection defense, and SSRF protection."""

    def test_normalize_target_url_schemes(self):
        # Missing scheme defaults to https://
        assert http_security_validator.normalize_target_url("example.com") == "https://example.com/"
        assert http_security_validator.normalize_target_url("http://example.com/test") == "http://example.com/test"
        assert http_security_validator.normalize_target_url("https://example.com:8443/api") == "https://example.com:8443/api"

    def test_normalize_target_rejects_unsupported_schemes(self):
        with pytest.raises(ValueError, match="Unsupported scheme"):
            http_security_validator.normalize_target_url("ftp://example.com")
        with pytest.raises(ValueError, match="Unsupported scheme"):
            http_security_validator.normalize_target_url("file:///etc/passwd")
        with pytest.raises(ValueError, match="Unsupported scheme"):
            http_security_validator.normalize_target_url("gopher://127.0.0.1")

    def test_crlf_header_injection_rejection(self):
        with pytest.raises(ValueError, match="CRLF injection"):
            http_security_validator.sanitize_headers({"X-Test\r\nInjected": "Value"})
        with pytest.raises(ValueError, match="CRLF injection"):
            http_security_validator.sanitize_headers({"X-Test": "Value\r\nSet-Cookie: evil=true"})

    def test_ssrf_rejection_for_localhost_and_private_ips(self):
        # Localhost
        valid, err, _ = http_security_validator.validate_scope("http://localhost:8080", allow_private=False)
        assert valid is False
        assert "restricted" in err.lower() or "loopback" in err.lower()

        # 127.0.0.1
        valid, err, _ = http_security_validator.validate_scope("http://127.0.0.1", allow_private=False)
        assert valid is False

        # RFC 1918 Private ranges
        valid, err, _ = http_security_validator.validate_scope("http://192.168.1.1", allow_private=False)
        assert valid is False
        assert "private" in err.lower()

        valid, err, _ = http_security_validator.validate_scope("http://10.0.0.1", allow_private=False)
        assert valid is False

        # Cloud Metadata endpoint (169.254.169.254)
        valid, err, _ = http_security_validator.validate_scope("http://169.254.169.254", allow_private=False)
        assert valid is False

    def test_allow_private_authorization(self):
        valid, err, _ = http_security_validator.validate_scope("http://192.168.1.100", allow_private=True)
        assert valid is True

    def test_redirect_ssrf_validation(self):
        # Redirect to private IP must be blocked
        is_valid, dest, err = http_security_validator.validate_redirect(
            "https://example.com",
            "http://192.168.1.1/admin",
            allow_private=False,
        )
        assert is_valid is False
        assert "192.168.1.1" in dest
        assert err is not None

        # Relative safe redirect
        is_valid, dest, err = http_security_validator.validate_redirect(
            "https://example.com/page1",
            "/page2",
            allow_private=False,
        )
        assert is_valid is True
        assert dest == "https://example.com/page2"


# ---------------------------------------------------------------------------
# 2. HTTP Status & Transport Error Classification
# ---------------------------------------------------------------------------


class TestHttpStatusClassifier:
    """Verifies response status and transport error classification."""

    def test_classify_success_and_subtypes(self):
        cat, cls = http_status_classifier.classify(200)
        assert cat == ResponseCategory.SUCCESSFUL_RESPONSE
        assert cls == HttpStatusClass.SUCCESS

        cat, cls = http_status_classifier.classify(204)
        assert cat == ResponseCategory.NO_CONTENT
        assert cls == HttpStatusClass.SUCCESS

        cat, cls = http_status_classifier.classify(206)
        assert cat == ResponseCategory.PARTIAL_CONTENT
        assert cls == HttpStatusClass.SUCCESS

    def test_classify_client_and_server_errors(self):
        assert http_status_classifier.classify(401)[0] == ResponseCategory.AUTHENTICATION_REQUIRED
        assert http_status_classifier.classify(403)[0] == ResponseCategory.FORBIDDEN
        assert http_status_classifier.classify(404)[0] == ResponseCategory.NOT_FOUND
        assert http_status_classifier.classify(405)[0] == ResponseCategory.METHOD_NOT_ALLOWED
        assert http_status_classifier.classify(429)[0] == ResponseCategory.RATE_LIMITED
        assert http_status_classifier.classify(400)[0] == ResponseCategory.CLIENT_ERROR
        assert http_status_classifier.classify(500)[0] == ResponseCategory.SERVER_ERROR
        assert http_status_classifier.classify(503)[0] == ResponseCategory.SERVER_ERROR

    def test_classify_transport_errors(self):
        # Preserves transport error distinction without collapsing into 404
        assert http_status_classifier.classify(0, "Connection timed out")[0] == ResponseCategory.TIMEOUT
        assert http_status_classifier.classify(0, "Connection refused")[0] == ResponseCategory.CONNECTION_REFUSED
        assert http_status_classifier.classify(0, "SSL: CERTIFICATE_VERIFY_FAILED")[0] == ResponseCategory.TLS_FAILURE
        assert http_status_classifier.classify(0, "Name or service not known (getaddrinfo failed)")[0] == ResponseCategory.DNS_FAILURE
        assert http_status_classifier.classify(0, "Payload oversized exceeding maximum size")[0] == ResponseCategory.OVERSIZED_RESPONSE


# ---------------------------------------------------------------------------
# 3. Header Intelligence & Cookie Parsing
# ---------------------------------------------------------------------------


class TestHeaderAndCookieIntelligence:
    """Verifies header normalization, security header tagging, and cookie redaction."""

    def test_parse_headers(self):
        raw = {
            "Server": "nginx/1.24.0",
            "Content-Type": "text/html; charset=utf-8",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "X-Custom-Header": "AlphaBeta",
        }
        norm_map, obs_list = header_intelligence_engine.parse_headers(raw)
        assert norm_map["server"] == "nginx/1.24.0"
        assert norm_map["content-type"] == "text/html; charset=utf-8"

        # Security header detection
        hsts = next(h for h in obs_list if h.name == "strict-transport-security")
        assert hsts.is_security_header is True
        assert hsts.original_name == "Strict-Transport-Security"

        custom = next(h for h in obs_list if h.name == "x-custom-header")
        assert custom.is_custom is True

    def test_cookie_metadata_and_sensitive_redaction(self):
        raw_cookie = "session_token=secret_xyz123; Domain=example.com; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=3600"
        cookies = header_intelligence_engine.parse_cookies([raw_cookie], redact_values=True)
        assert len(cookies) == 1
        c = cookies[0]

        assert c.name == "session_token"
        assert c.domain == "example.com"
        assert c.path == "/"
        assert c.secure is True
        assert c.http_only is True
        assert c.same_site == "Strict"
        assert c.max_age == 3600
        assert c.is_redacted is True
        assert c.raw_value_masked == "[REDACTED]"
        assert "secret_xyz123" not in c.raw_value_masked


# ---------------------------------------------------------------------------
# 4. Content-Type & Bounded Body Metadata
# ---------------------------------------------------------------------------


class TestContentClassificationAndBodyExtraction:
    """Verifies declared and detected content-type classification and safe HTML parsing."""

    def test_content_type_classification(self):
        assert content_classification_engine.classify_content_type("text/html; charset=utf-8", None) == ContentTypeCategory.HTML
        assert content_classification_engine.classify_content_type("application/json", None) == ContentTypeCategory.JSON
        assert content_classification_engine.classify_content_type("application/pdf", None) == ContentTypeCategory.PDF
        assert content_classification_engine.classify_content_type(None, b"<!DOCTYPE html><html>") == ContentTypeCategory.HTML
        assert content_classification_engine.classify_content_type(None, b'{"status": "ok"}') == ContentTypeCategory.JSON

    def test_extract_body_metadata(self):
        html = """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <title>ACME Security Corp</title>
            <meta name="generator" content="WordPress 6.4.2" />
            <meta name="description" content="Leading Cyber Intelligence Platform" />
            <link rel="canonical" href="https://example.com/home" />
            <link rel="icon" href="/favicon.ico" />
            <link rel="stylesheet" href="/assets/style.css" />
            <script src="/js/app.js"></script>
        </head>
        <body>
            <a href="/login">Login</a>
            <img src="/img/logo.png" />
        </body>
        </html>
        """
        meta = content_classification_engine.extract_body_metadata(html)
        assert meta.title == "ACME Security Corp"
        assert meta.html_language == "en"
        assert meta.meta_generator == "WordPress 6.4.2"
        assert meta.canonical_url == "https://example.com/home"
        assert meta.favicon_url == "/favicon.ico"
        assert meta.links_count == 1
        assert meta.scripts_count == 1
        assert meta.stylesheets_count == 1
        assert meta.static_assets_count == 1
        assert len(meta.body_sha256) == 64


# ---------------------------------------------------------------------------
# 5. Technology Fingerprinting
# ---------------------------------------------------------------------------


class TestTechnologyFingerprinting:
    """Verifies evidence-based web technology and server component fingerprinting."""

    def test_fingerprint_server_and_cdn(self):
        headers = {
            "server": "nginx/1.24.0",
            "cf-ray": "8234abcd1234",
            "x-powered-by": "Next.js",
        }
        obs = technology_fingerprint_engine.fingerprint(headers=headers, cookies=[])
        tech_names = {t.technology_name for t in obs}
        assert "Nginx" in tech_names
        assert "Cloudflare" in tech_names
        assert "Next.js" in tech_names

        nginx = next(t for t in obs if t.technology_name == "Nginx")
        assert nginx.version_hint == "1.24.0"
        assert nginx.category == TechnologyCategory.WEB_SERVER

    def test_fingerprint_via_cookie_and_meta(self):
        cookies = [
            CookieMetadata(name="PHPSESSID", path="/", is_redacted=True),
            CookieMetadata(name="csrftoken", path="/", is_redacted=True),
        ]
        meta = content_classification_engine.extract_body_metadata(
            '<meta name="generator" content="WordPress 6.4.2" />'
        )
        obs = technology_fingerprint_engine.fingerprint(
            headers={},
            cookies=cookies,
            body_metadata=meta,
        )
        tech_names = {t.technology_name for t in obs}
        assert "PHP" in tech_names
        assert "Django" in tech_names
        assert "WordPress" in tech_names


# ---------------------------------------------------------------------------
# 6. Response Fingerprinting & History / Comparison
# ---------------------------------------------------------------------------


class TestResponseFingerprintAndHistory:
    """Verifies response fingerprinting, differential comparison, and timeline tracking."""

    def test_response_comparison(self):
        from reconx.core.http.models import HttpStatusClass

        obs_a = HttpResponseObservation(
            observation_id="test-1",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            headers={"server": "nginx", "content-type": "text/html"},
            content_type_declared="text/html",
            size_bytes=1024,
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
            fingerprint=http_history_engine.compute_fingerprint(200, "text/html", 1024, {"server": "nginx"}),
        )

        obs_b = HttpResponseObservation(
            observation_id="test-2",
            target="sub.example.com",
            requested_url="https://sub.example.com/",
            final_url="https://sub.example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            headers={"server": "nginx", "content-type": "text/html"},
            content_type_declared="text/html",
            size_bytes=1024,
            redirect_chain=RedirectChain(initial_url="https://sub.example.com/", final_url="https://sub.example.com/"),
            fingerprint=http_history_engine.compute_fingerprint(200, "text/html", 1024, {"server": "nginx"}),
        )

        comp = http_history_engine.compare_responses(obs_a, obs_b)
        assert comp.is_exact_match is True
        assert comp.status_match is True
        assert comp.similarity_score == 1.0

    def test_historical_change_tracking(self):
        from datetime import datetime, timezone
        from reconx.core.http.models import HttpStatusClass

        t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
        t1 = datetime(2026, 11, 21, tzinfo=timezone.utc)

        obs_old = HttpResponseObservation(
            observation_id="old-1",
            target="example.com",
            requested_url="http://example.com/",
            final_url="http://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            headers={"server": "Apache/2.4.41"},
            timestamp=t0,
            redirect_chain=RedirectChain(initial_url="http://example.com/", final_url="http://example.com/"),
        )

        obs_new = HttpResponseObservation(
            observation_id="new-1",
            target="example.com",
            requested_url="http://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=301,
            status_class=HttpStatusClass.REDIRECT,
            response_category=ResponseCategory.REDIRECT,
            headers={"server": "cloudflare"},
            timestamp=t1,
            redirect_chain=RedirectChain(initial_url="http://example.com/", final_url="https://example.com/"),
        )

        diff = http_history_engine.track_historical_change(obs_old, obs_new)
        assert diff.status_changed is True
        assert diff.old_status == 200
        assert diff.new_status == 301
        assert diff.server_changed is True
        assert diff.redirect_changed is True
        assert diff.change_confidence == ChangeConfidence.CONFIRMED


# ---------------------------------------------------------------------------
# 7. Safe HTTP Engine Execution (Mocked Network Operations)
# ---------------------------------------------------------------------------


class TestHttpExecutionEngine:
    """Verifies HTTP probe execution, redirect processing, and size limits using safe mocks."""

    @patch("requests.Session.request")
    def test_execute_get_successful(self, mock_req):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.reason = "OK"
        mock_resp.headers = {
            "Server": "nginx/1.24.0",
            "Content-Type": "text/html; charset=utf-8",
            "Strict-Transport-Security": "max-age=31536000",
        }
        mock_resp.iter_content.return_value = [b"<!DOCTYPE html><html><head><title>Test</title></head></html>"]
        mock_req.return_value = mock_resp

        obs = http_execution_engine.execute_probe("https://example.com")
        assert obs.is_error is False
        assert obs.status_code == 200
        assert obs.headers["server"] == "nginx/1.24.0"
        assert obs.content_type_detected == ContentTypeCategory.HTML
        assert obs.body_metadata.title == "Test"

    @patch("requests.Session.request")
    def test_execute_redirect_chain_tracing(self, mock_req):
        # First request returns 301 to https://example.com/
        resp1 = MagicMock()
        resp1.status_code = 301
        resp1.headers = {"Location": "https://example.com/", "Server": "nginx"}

        # Second request returns 200
        resp2 = MagicMock()
        resp2.status_code = 200
        resp2.reason = "OK"
        resp2.headers = {"Server": "nginx", "Content-Type": "text/html"}
        resp2.iter_content.return_value = [b"<html>Hello</html>"]

        mock_req.side_effect = [resp1, resp2]

        obs = http_execution_engine.execute_probe("http://example.com")
        assert obs.redirect_chain.has_redirects is True
        assert obs.redirect_chain.hop_count == 1
        assert obs.redirect_chain.scheme_transition == "http_to_https"
        assert obs.final_url == "https://example.com/"

    @patch("requests.Session.request")
    def test_execute_redirect_loop_defense(self, mock_req):
        # A redirect loop between /a and /b
        resp_a = MagicMock()
        resp_a.status_code = 302
        resp_a.reason = "Found"
        resp_a.headers = {"Location": "https://example.com/b"}
        resp_a.iter_content.return_value = []

        resp_b = MagicMock()
        resp_b.status_code = 302
        resp_b.reason = "Found"
        resp_b.headers = {"Location": "https://example.com/a"}
        resp_b.iter_content.return_value = []

        mock_req.side_effect = [resp_a, resp_b, resp_a]

        obs = http_execution_engine.execute_probe("https://example.com/a")
        assert obs.redirect_chain.is_loop is True


# ---------------------------------------------------------------------------
# 8. CLI Integration Tests
# ---------------------------------------------------------------------------


class TestHttpCLI:
    """Verifies Typer CLI commands for HTTP intelligence."""

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_cli_probe(self, mock_inspect):
        from reconx.core.http.models import HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="test-probe",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            headers={"server": "nginx"},
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        result = runner.invoke(cli_app, ["http", "probe", "example.com"])
        assert result.exit_code == 0
        assert "HTTP Intelligence" in result.output
        assert "example.com" in result.output
        assert "200" in result.output

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_cli_headers(self, mock_inspect):
        from reconx.core.http.models import HttpHeaderObservation, HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="test-h",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            headers={"server": "nginx"},
            header_observations=[HttpHeaderObservation(name="server", original_name="Server", value="nginx")],
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        result = runner.invoke(cli_app, ["http", "headers", "example.com"])
        assert result.exit_code == 0
        assert "Response Headers" in result.output
        assert "nginx" in result.output

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_cli_cookies(self, mock_inspect):
        from reconx.core.http.models import HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="test-c",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            cookies=[CookieMetadata(name="auth_token", secure=True, http_only=True, is_redacted=True)],
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        result = runner.invoke(cli_app, ["http", "cookies", "example.com"])
        assert result.exit_code == 0
        assert "Cookie Metadata" in result.output
        assert "auth_token" in result.output

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_cli_tech(self, mock_inspect):
        from reconx.core.http.models import HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="test-t",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            technologies=[
                TechnologyObservation(
                    technology_name="Cloudflare",
                    category=TechnologyCategory.CDN,
                    confidence=1.0,
                    evidence_source="HEADER",
                    matched_pattern="server: cloudflare",
                )
            ],
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        result = runner.invoke(cli_app, ["http", "tech", "example.com"])
        assert result.exit_code == 0
        assert "Web Technologies" in result.output
        assert "Cloudflare" in result.output


# ---------------------------------------------------------------------------
# 9. REST API Integration Tests
# ---------------------------------------------------------------------------


class TestHttpAPI:
    """Verifies FastAPI REST endpoints for HTTP intelligence."""

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_api_probe(self, mock_inspect):
        from reconx.core.http.models import HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="api-probe",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            headers={"server": "nginx"},
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        resp = client.post("/api/v1/http/probe", json={"target": "example.com"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["target"] == "example.com"
        assert data["status_code"] == 200

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_api_headers(self, mock_inspect):
        from reconx.core.http.models import HttpHeaderObservation, HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="api-h",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            header_observations=[HttpHeaderObservation(name="server", original_name="Server", value="nginx")],
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        resp = client.get("/api/v1/http/headers", params={"target": "example.com"})
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert data[0]["name"] == "server"

    @patch("reconx.core.http.service.http_intelligence_service.inspect_url")
    def test_api_export(self, mock_inspect):
        from reconx.core.http.models import HttpStatusClass

        mock_inspect.return_value = HttpResponseObservation(
            observation_id="api-exp",
            target="example.com",
            requested_url="https://example.com/",
            final_url="https://example.com/",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            redirect_chain=RedirectChain(initial_url="https://example.com/", final_url="https://example.com/"),
        )

        resp = client.get("/api/v1/http/export", params={"target": "example.com", "format_type": "json"})
        assert resp.status_code == 200
        assert "application/json" in resp.headers["content-type"]
