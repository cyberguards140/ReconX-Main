# STAGE 48 — Conservative Brand & Product Indicator Intelligence

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Signature Catalogue & Attribution Safeguard (`src/reconx/core/visual_intel/brands.py`)

`BrandAndProductIndicatorEngine` evaluates 15 curated interface product families (`GitLab`, `Grafana`, `Keycloak`, `Jenkins`, `Okta`, `Auth0`, `Swagger / OpenAPI`, `Roundcube`, `Kubernetes Dashboard`, `Nginx`, `Apache`, `Argo CD`, `SonarQube`, `Kibana`, `WordPress`) combining strong phrases (`+0.45`), `<title>` anchors (`+0.35`), `<img alt/src>` logo hints (`+0.30`), generator/tech corroboration (`+0.25`), and weak context hints (`+0.10`).

## 2. Strict Non-Attribution Guarantee

- `ownership_claimed` is **always** `False` (`forbid_ownership_claim_from_visual=True` mandatory guard).
- Single-signal incidental mentions `< 0.35` are suppressed when `enable_false_positive_filter=True`.
- Competing brand hits are preserved in `competing_candidates` and downgrade `verification_status` from `corroborated_indicator` to `unverified_indicator`.
