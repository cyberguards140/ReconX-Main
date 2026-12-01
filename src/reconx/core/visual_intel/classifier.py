"""
ReconX Stage 48 — Evidence-Backed Page Content, Login & Interface Classification Engine.

Strictly separates URL path hints from multi-signal visual/DOM confirmation:
- Never classifies an administrative interface solely from `/admin` URL paths
- Preserves supporting signals, contradictory signals, alternatives & confidence calibration
- Never treats login/portal presence as vulnerability proof
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from reconx.core.visual_intel.models import (
    InterfaceSubtype,
    PageCategory,
    PageClassificationResult,
    VISUAL_INTEL_VERSION,
)


def _norm_blob(*parts: str) -> str:
    return " ".join(p.lower() for p in parts if p).strip()


class PageContentAndInterfaceClassifier:
    """Multi-signal rule-based page & portal classifier with explicit anti-FP controls."""

    @staticmethod
    def classify(
        *,
        capture_id: str,
        url: str,
        http_status: Optional[int],
        dom_features: Dict[str, Any],
        ocr_text: str = "",
        tech_hints: Optional[List[str]] = None,
        workspace_id: str = "default",
        target_scope: str = "default",
    ) -> PageClassificationResult:
        title = str(dom_features.get("title") or "")
        meta_desc = str(dom_features.get("meta_description") or "")
        headings = " ".join(dom_features.get("headings") or [])
        buttons = " ".join(dom_features.get("buttons") or [])
        visible_text = str(dom_features.get("visible_text") or "")
        has_pw = bool(dom_features.get("has_password_input", False))
        has_txt = bool(dom_features.get("has_text_input", False))
        forms_cnt = int(dom_features.get("forms_count", 0) or 0)
        links_cnt = int(dom_features.get("links_count", 0) or 0)
        parsed = urlparse(url)
        path_l = (parsed.path or "/").lower()
        host_l = (parsed.hostname or "").lower()

        dom_blob = _norm_blob(title, meta_desc, headings, buttons, visible_text[:4000], ocr_text[:4000])
        tech_blob = _norm_blob(*(tech_hints or []))
        scores: Dict[PageCategory, float] = {}
        evidence: Dict[PageCategory, List[str]] = {}
        contradictions: List[str] = []
        rules_matched: List[str] = []

        def _add(cat: PageCategory, pts: float, sig: str, rule: str) -> None:
            scores[cat] = scores.get(cat, 0.0) + pts
            evidence.setdefault(cat, []).append(sig)
            if rule not in rules_matched:
                rules_matched.append(rule)

        # 1. Error & Maintenance & Default Server Pages (checked prominently so `/admin` 404 doesn't misclassify!)
        if http_status and http_status >= 400 and not has_pw:
            _add(PageCategory.ERROR_PAGE, 0.55, f"http_status={http_status}", "rule_http_error_status")
        if any(k in dom_blob for k in ("404 not found", "page not found", "403 forbidden", "500 internal server error", "502 bad gateway", "503 service unavailable", "access denied")):
            _add(PageCategory.ERROR_PAGE, 0.50, "dom_error_text", "rule_dom_error_banner")

        if any(k in dom_blob for k in ("under maintenance", "scheduled maintenance", "we will be right back", "temporarily unavailable due to maintenance")):
            _add(PageCategory.MAINTENANCE_PAGE, 0.78, "maintenance_banner_text", "rule_maintenance_banner")

        if any(k in dom_blob for k in ("welcome to nginx", "apache2 ubuntu default page", "iis windows server", "test page for the nginx http server", "it works!")):
            _add(PageCategory.DEFAULT_SERVER_PAGE, 0.85, "default_webserver_signature", "rule_default_server_banner")

        # 2. Authentication / Login / Registration / MFA / Webmail / VPN / Remote Access
        subtype = InterfaceSubtype.NONE
        if has_pw:
            _add(PageCategory.LOGIN_PAGE, 0.50, "dom:input[type=password]", "rule_password_input")
            subtype = InterfaceSubtype.LOGIN_INTERFACE
        if any(k in dom_blob for k in ("sign in", "log in", "login", "username", "single sign-on", "sso", "forgot password")):
            _add(PageCategory.LOGIN_PAGE, 0.32, "dom:auth_labels", "rule_login_labels")
            if subtype == InterfaceSubtype.NONE:
                subtype = InterfaceSubtype.LOGIN_INTERFACE
        if any(k in dom_blob for k in ("create account", "sign up", "register", "confirm password")) and not any(k in dom_blob for k in ("already have an account", "sign in to")):
            _add(PageCategory.REGISTRATION_PAGE, 0.58, "dom:registration_labels", "rule_registration_form")
            subtype = InterfaceSubtype.REGISTRATION_INTERFACE
        if any(k in dom_blob for k in ("reset password", "forgot your password", "password recovery")) and not ("sign in" in dom_blob and has_pw):
            subtype = InterfaceSubtype.PASSWORD_RESET_INTERFACE
        if any(k in dom_blob for k in ("two-factor", "2fa", "multi-factor", "one-time code", "authenticator app", "otp", "verification code")):
            _add(PageCategory.AUTHENTICATION_PORTAL, 0.65, "dom:mfa_prompt", "rule_mfa_prompt")
            subtype = InterfaceSubtype.MFA_INTERFACE
        if any(k in dom_blob for k in ("oauth", "openid connect", "saml", "single sign-on", "authorize application")):
            _add(PageCategory.AUTHENTICATION_PORTAL, 0.62, "dom:sso_federation", "rule_auth_portal")
        if any(k in dom_blob for k in ("webmail", "roundcube", "inbox", "squirrelmail", "outlook web", "mailboxes")):
            _add(PageCategory.WEBMAIL_INTERFACE, 0.72, "dom:webmail_indicators", "rule_webmail")
            subtype = InterfaceSubtype.WEBMAIL
        if any(k in dom_blob for k in ("ssl vpn", "anyconnect", "globalprotect", "fortigate", "pulse secure", "openvpn", "wireguard portal")):
            _add(PageCategory.VPN_PORTAL, 0.76, "dom:vpn_portal_terms", "rule_vpn_portal")
            subtype = InterfaceSubtype.REMOTE_ACCESS_PORTAL
        if any(k in dom_blob for k in ("remote desktop", "citrix workspace", "guacamole", "vnc", "rdp web client")):
            _add(PageCategory.REMOTE_ACCESS_PORTAL, 0.74, "dom:remote_access_terms", "rule_remote_access")
            subtype = InterfaceSubtype.REMOTE_ACCESS_PORTAL

        # 3. Admin / Dashboard / Cloud / Network Appliance (NEVER solely from `/admin` URL!)
        admin_text_hit = any(k in dom_blob for k in ("admin panel", "administration console", "system settings", "user management", "manage users", "superuser", "site administration"))
        dash_text_hit = any(k in dom_blob for k in ("dashboard", "overview", "metrics", "analytics", "telemetry", "widgets", "recent activity"))
        cloud_hit = any(k in dom_blob for k in ("cloud console", "kubernetes", "clusters", "deployments", "workspaces", "iam roles", "buckets"))
        net_app_hit = any(k in dom_blob for k in ("router", "firewall", "gateway configuration", "wan", "vlan", "switch ports", "appliance"))

        if admin_text_hit:
            _add(PageCategory.ADMINISTRATIVE_INTERFACE, 0.70, "dom:admin_console_content", "rule_admin_content")
            subtype = InterfaceSubtype.ADMIN_DASHBOARD
        if dash_text_hit and not has_pw:
            _add(PageCategory.DASHBOARD, 0.68, "dom:dashboard_widgets_content", "rule_dashboard_content")
            if subtype == InterfaceSubtype.NONE:
                subtype = InterfaceSubtype.USER_DASHBOARD
        if cloud_hit:
            _add(PageCategory.CLOUD_MANAGEMENT_INTERFACE, 0.72, "dom:cloud_control_terms", "rule_cloud_console")
            subtype = InterfaceSubtype.CLOUD_CONTROL_PANEL
        if net_app_hit:
            _add(PageCategory.NETWORK_APPLIANCE_INTERFACE, 0.74, "dom:network_appliance_terms", "rule_network_appliance")
            subtype = InterfaceSubtype.NETWORK_MANAGEMENT_PORTAL

        if "/admin" in path_l and not admin_text_hit:
            contradictions.append("Path contains '/admin' but visible page content lacks administrative interface confirmation; withheld admin classification.")

        # 4. API Docs / Developer / Docs / Support / Status / Blog / Search / E-Commerce
        if any(k in dom_blob for k in ("swagger ui", "openapi", "redoc", "graphql playground", "endpoints", "request body", "bearerauth")):
            _add(PageCategory.API_DOCUMENTATION, 0.78, "dom:api_doc_ui", "rule_api_docs")
        if any(k in dom_blob for k in ("documentation", "getting started", "reference guide", "table of contents", "quickstart")) or path_l.startswith("/docs"):
            _add(PageCategory.DOCUMENTATION, 0.58, "dom:docs_structure", "rule_documentation")
        if any(k in dom_blob for k in ("developer portal", "api keys", "sdk reference", "webhooks guide")):
            _add(PageCategory.DEVELOPER_PORTAL, 0.68, "dom:developer_portal", "rule_dev_portal")
        if any(k in dom_blob for k in ("help center", "support ticket", "knowledge base", "contact support", "submit a request")):
            _add(PageCategory.SUPPORT_PORTAL, 0.70, "dom:support_portal", "rule_support_portal")
        if any(k in dom_blob for k in ("all systems operational", "incident history", "uptime", "service status", "degraded performance")):
            _add(PageCategory.STATUS_PAGE, 0.76, "dom:status_page", "rule_status_page")
        if any(k in dom_blob for k in ("add to cart", "checkout", "shopping cart", "price", "$", "buy now")) and any(k in dom_blob for k in ("cart", "shipping")):
            _add(PageCategory.ECOMMERCE_PAGE, 0.64, "dom:ecommerce_checkout", "rule_ecommerce")
        if any(k in dom_blob for k in ("search results", "search...", "filter results")) and has_txt:
            _add(PageCategory.SEARCH_PAGE, 0.52, "dom:search_box", "rule_search_page")
        if any(k in dom_blob for k in ("published on", "read more", "posted by", "articles", "blog")):
            _add(PageCategory.BLOG, 0.55, "dom:article_metadata", "rule_blog")
        if path_l in ("", "/") and not scores and visible_text:
            if any(k in dom_blob for k in ("pricing", "features", "enterprise", "about us", "platform")):
                _add(PageCategory.PRODUCT_WEBSITE, 0.54, "dom:marketing_sections", "rule_product_landing")
            elif links_cnt >= 3:
                _add(PageCategory.LANDING_PAGE, 0.52, "dom:root_links", "rule_root_landing")

        if "grafana" in tech_blob and not scores:
            _add(PageCategory.DASHBOARD, 0.50, "tech_hint:grafana", "rule_tech_grafana")

        if not scores:
            return PageClassificationResult(
                capture_id=capture_id,
                workspace_id=workspace_id,
                target_scope=target_scope,
                primary_category=PageCategory.UNKNOWN,
                interface_subtype=subtype,
                supporting_signals=["insufficient_structural_signals"],
                contradictory_signals=contradictions,
                rules_matched=rules_matched,
                confidence_score=0.25,
                rule_version=VISUAL_INTEL_VERSION,
            )

        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
        top_cat, top_raw = ranked[0]
        conf = round(min(0.96, max(0.30, top_raw)), 2)
        if len(ranked) > 1 and ranked[1][1] >= top_raw * 0.8:
            contradictions.append(f"Competing classification '{ranked[1][0].value}' scored closely ({ranked[1][1]:.2f} vs {top_raw:.2f}).")

        alts = [
            {"category": c.value, "score": round(min(0.95, s), 2), "signals": evidence.get(c, [])}
            for c, s in ranked[1:4]
        ]

        return PageClassificationResult(
            capture_id=capture_id,
            workspace_id=workspace_id,
            target_scope=target_scope,
            primary_category=top_cat,
            interface_subtype=subtype,
            alternatives=alts,
            supporting_signals=evidence.get(top_cat, []),
            contradictory_signals=contradictions,
            rules_matched=rules_matched,
            confidence_score=conf,
            rule_version=VISUAL_INTEL_VERSION,
            evidence_refs=[capture_id, f"http_status:{http_status}", f"forms:{forms_cnt}"],
        )
