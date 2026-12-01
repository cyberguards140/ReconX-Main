# ReconX Stage 36 — Shared Parameter Catalogue Report

## 1. Cross-Endpoint Reuse & Semantic Grouping

`ParameterCorrelator.build_shared_catalogue` groups consolidated `ParameterRecord` entries by `normalized_name` to identify shared cross-endpoint API conventions (`SharedParameterGroup` persisted in `api_param_shared_groups`):

- Emits a shared group whenever `endpoint_count > 1`, `application_count > 1`, or the name matches a known semantic category in `SEMANTIC_CATEGORY_CATALOGUE`:
  - `pagination`: `page`, `per_page`, `pagesize`, `limit`, `offset`, `start`, `count`, `take`, `skip`
  - `sorting`: `sort`, `sort_by`, `order`, `order_by`, `dir`, `direction`, `asc`, `desc`
  - `filtering`: `filter`, `filters`, `where`, `status`, `category`, `type`, `tag`, `from`, `to`, `since`, `until`
  - `search`: `q`, `query`, `search`, `keyword`, `term`, `find`, `match`
  - `locale_timezone`: `lang`, `language`, `locale`, `tz`, `timezone`, `region`, `country`, `currency`
  - `versioning`: `v`, `ver`, `version`, `api_version`
  - `cursor_continuation`: `cursor`, `next_cursor`, `prev_cursor`, `next_token`, `page_token`, `after`, `before`, `continuation`
  - `authentication` / `session` / `identifier` (`id`, `*_id`, `uuid`, `slug`)
- Verified in `test_static_js_graphql_headers_cookies_and_cross_stage_correlation`: `page` detected across `/v1/users/{user_id}` and `/v1/orders` with `SemanticCategory.PAGINATION` and `endpoint_count >= 2`.
