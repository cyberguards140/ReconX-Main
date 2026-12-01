# STAGE 44 — Web & Application Correlation

Implemented via `rule:web_origin_app_redirect` in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py):
- Derives `hostname_serves_web_origin` deterministically from `web_origin` URLs and ingests `web_origins` / `web_endpoints` / `url_redirects_to_url` / `web_origin_hosts_application` / `application_contains_page` / `page_references_resource`.
- Redirect edges explicitly carry `ownership_implied = False` so temporary or third-party redirects never imply application identity or ownership.
