# ReconX Stage 38 — Third-Party Integration Intelligence

## 1. First-Party vs Third-Party Classification (`enable_third_party_classification`)

Stage 38 isolates external SaaS, analytics, tag managers, error monitoring, and third-party SDKs from core application frameworks/servers so external tags never masquerade as core backend infrastructure:

- **Third-Party Marked Categories / Technologies**:
  - `TechCategory.ANALYTICS_MONITORING` (`Google Analytics`, `Google Tag Manager`, `Sentry`, `Datadog`, `New Relic`, `Segment`, `Matomo`, etc.) -> `is_third_party=True`, `TechScopeLevel.THIRD_PARTY_INTEGRATION`.
  - External SaaS auth SDKs (`Auth0`, `Okta`, `Firebase Authentication`).
- **Filtering & Graph Separation**:
  - Queryable via `query_detections(..., third_party_only=True)`, CLI `reconx tech-intel list <sid> --third-party`, REST `GET /api/v1/tech-intel/sessions/{id}/detections?third_party_only=true`, and Dashboard V2's **"3P Integrations"** tab + `3P Only` checkbox.
  - Projected into Stage 22 `TopologyNode(scope="OUT_OF_SCOPE" if d.is_third_party else "IN_SCOPE")` cleanly.
