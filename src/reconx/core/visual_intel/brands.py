"""
ReconX Stage 48 — Conservative Brand & Product Indicator Intelligence.

Maintains a local versioned signature catalogue cleanly.
Never infers ownership from logo/text indicators (`ownership_claimed = False` always).
Preserves competing candidates and multi-signal corroboration.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from reconx.core.visual_intel.models import BrandIndicatorResult, VISUAL_INTEL_VERSION

# (brand_name, product_family, required_signals_any, strong_signals, weak_signals)
_BRAND_CATALOGUE: List[Tuple[str, str, Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]] = [
    ("GitLab", "GitLab SCM / DevOps", ("gitlab",), ("gitlab community edition", "gitlab enterprise", "sign in · gitlab"), ("git", "merge requests")),
    ("Grafana", "Grafana Observability", ("grafana",), ("welcome to grafana", "grafana-app"), ("dashboards", "prometheus")),
    ("Keycloak", "Keycloak IAM / SSO", ("keycloak",), ("sign in to your account", "kc-login", "keycloak"), ("realm", "openid")),
    ("Jenkins", "Jenkins CI/CD", ("jenkins",), ("dashboard [jenkins]", "welcome to jenkins", "manage jenkins"), ("build history",)),
    ("Okta", "Okta Identity Cloud", ("okta",), ("powered by okta", "okta-sign-in"), ("single sign-on",)),
    ("Auth0", "Okta Auth0 Lock", ("auth0",), ("auth0-lock", "powered by auth0"), ("universal login",)),
    ("Swagger / OpenAPI", "API Documentation UI", ("swagger", "openapi"), ("swagger-ui", "swagger ui", "openapi specification"), ("try it out",)),
    ("Roundcube", "Roundcube Webmail", ("roundcube",), ("roundcube webmail", "rcmloginuser"), ("webmail",)),
    ("Kubernetes Dashboard", "Kubernetes Control UI", ("kubernetes",), ("kubernetes dashboard", "kube-system"), ("namespaces", "pods")),
    ("Nginx", "Nginx HTTP Server", ("nginx",), ("welcome to nginx!", "test page for the nginx"), ("http server",)),
    ("Apache", "Apache HTTP Server", ("apache",), ("apache2 ubuntu default page", "it works!"), ("http server",)),
    ("Argo CD", "Argo CD GitOps", ("argo cd", "argocd"), ("argo cd", "applicationsets"), ("sync status",)),
    ("SonarQube", "SonarQube Code Quality", ("sonarqube",), ("welcome to sonarqube", "sonarsource"), ("quality gate",)),
    ("Kibana", "Elastic Kibana", ("kibana",), ("welcome to elastic", "loading kibana"), ("discover", "visualize")),
    ("WordPress", "WordPress CMS", ("wordpress", "wp-login", "wp-content"), ("powered by wordpress", "wp-login.php", "wp-submit"), ("blog",)),
]


class BrandAndProductIndicatorEngine:
    """Identifies conservative brand/product interface hints with false-positive filtering."""

    @staticmethod
    def detect(
        *,
        capture_id: str,
        dom_features: Dict[str, Any],
        ocr_text: str = "",
        tech_hints: List[str] | None = None,
        enable_fp_filter: bool = True,
        workspace_id: str = "default",
        target_scope: str = "default",
    ) -> List[BrandIndicatorResult]:
        title = str(dom_features.get("title") or "").lower()
        vis = str(dom_features.get("visible_text") or "").lower()
        gen = str(dom_features.get("generator") or "").lower()
        alts = " ".join(dom_features.get("img_alts") or []).lower()
        srcs = " ".join(dom_features.get("img_srcs") or []).lower()
        tech = " ".join(tech_hints or []).lower()
        combined = " ".join((title, gen, alts, srcs, vis[:4000], ocr_text[:3000].lower(), tech))

        # Suppress placeholder/documentation-only pages mentioning multiple tool names in passing if no strong anchor
        matches: List[Tuple[str, str, List[str], float, str]] = []
        for brand, family, anchor_terms, strong, weak in _BRAND_CATALOGUE:
            sigs: List[str] = []
            kind = "text_metadata"
            score = 0.0
            has_anchor = any(a in combined for a in anchor_terms)
            if not has_anchor:
                continue
            for st in strong:
                if st in combined:
                    score += 0.45
                    sigs.append(f"strong:{st}")
            if any(a in title for a in anchor_terms):
                score += 0.35
                sigs.append("title_match")
            if any(a in alts or a in srcs for a in anchor_terms):
                score += 0.30
                sigs.append("logo_asset_or_alt_match")
                kind = "logo_or_asset"
            if any(a in gen or a in tech for a in anchor_terms):
                score += 0.25
                sigs.append("generator_or_tech_corroborated")
            for wk in weak:
                if wk in combined:
                    score += 0.10
                    sigs.append(f"context:{wk}")

            if enable_fp_filter and score < 0.35:
                continue
            matches.append((brand, family, sigs, round(min(0.92, score), 2), kind))

        all_names = [m[0] for m in matches]
        out: List[BrandIndicatorResult] = []
        for brand, family, sigs, conf, kind in matches:
            competing = [b for b in all_names if b != brand]
            status = "corroborated_indicator" if len(sigs) >= 2 and not competing else "unverified_indicator"
            out.append(
                BrandIndicatorResult(
                    capture_id=capture_id,
                    workspace_id=workspace_id,
                    target_scope=target_scope,
                    brand_name=brand,
                    product_family=family,
                    indicator_kind=kind,
                    evidence_signals=sigs,
                    competing_candidates=competing,
                    confidence_score=conf,
                    verification_status=status,
                    ownership_claimed=False,  # Strict rule: never claim ownership from visual indicators
                    rule_version=VISUAL_INTEL_VERSION,
                )
            )
        return out
