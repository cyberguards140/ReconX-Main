# ReconX Stage 37 — Third-Party Service Detection Report

## 1. Classification Logic (`classify_third_party_hint`)
When `enable_third_party_classification=True`, `security.py` classifies destination hosts relative to the calling application host:
1. Same host -> `is_third_party = False` (`application_backend` or `auth_service` if `/auth|/oauth|/login|/token|/sso`).
2. Different subdomain sharing the same registrable suffix -> `is_third_party = False`, `ServiceCategory.INTERNAL_SERVICE`.
3. External registrable domain -> `is_third_party = True`, classified via `THIRD_PARTY_SERVICE_HINTS`:
   - Payments: `stripe.com`, `paypal.com`, `braintreegateway.com`, `adyen.com` -> `payment_service`
   - Analytics/Monitoring: `google-analytics.com`, `googletagmanager.com`, `segment.io`, `segment.com`, `mixpanel.com`, `amplitude.com`, `hotjar.com`, `sentry.io`, `datadoghq.com` -> `analytics_service`
   - Identity/Auth: `auth0.com`, `okta.com`, `cognito-idp`, `accounts.google.com`, `login.microsoftonline.com` -> `auth_service`
   - CDN/Assets: `cdn.jsdelivr.net`, `unpkg.com`, `cdnjs.cloudflare.com` -> `content_service`
   - Unrecognized external hosts -> `third_party_api`

## 2. Graph Scope & Filtering
- Stage 22 projection marks third-party assets & target endpoints with `scope="OUT_OF_SCOPE"` and toggles cleanly via `include_third_party_relationships` (`--graph-third-party/--no-graph-third-party`).
- Dedicated views: `reconx app-comm third-party <sid>`, `GET /sessions/{id}/third-party`, and Dashboard V2 **Third-Party** sub-tab & `First-Party Only / Third-Party Only` scope filter.
