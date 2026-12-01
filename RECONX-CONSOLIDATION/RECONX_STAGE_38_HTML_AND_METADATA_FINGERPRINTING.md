# ReconX Stage 38 — HTML and Metadata Fingerprinting

## 1. Implementation (`ingestion.py`, `rules.py`)

- **Meta Generator Extraction (`_META_TAG_RE`)**: Parses `<meta name="generator" content="...">` against `5` `html_meta_regex` rules (`WordPress`, `Joomla!`, `Ghost`, `Astro`, etc.), extracting explicit disclosed versions (`EXPLICIT_DISCLOSED`).
- **Structural HTML Signatures (`16` `html_structural_regex` rules)**: Detects Next.js (`__NEXT_DATA__`, `/_next/data/`), React (`data-reactroot`, `data-reactid`), Nuxt (`window.__NUXT__`, `/_nuxt/`), Angular (`ng-version="..."`), Svelte (`svelte-*`), Gatsby (`id="___gatsby"`), Remix (`window.__remixContext`), WordPress (`/wp-content/`, `/wp-includes/`), Drupal (`Drupal.settings`), Django (`csrfmiddlewaretoken`), Spring Boot (`Whitelabel Error Page`), Chakra UI, Keycloak, and Auth0.
- **Embedded Passive Script/Stylesheet Tag Scanning (`_HTML_ASSET_URL_RE`)**: Evaluates up to `64` `<script src>` / `<link href>` URLs per document through `asset_path_regex` rules (`googletagmanager.com`, `google-analytics.com`, `sentry-cdn.com`, `_next/static/`, etc.) without fetching remote URLs.
- **Bounded & Redacted:** Scanning respects `max_response_metadata_bytes` (`524288` default) and `max_source_excerpt_length` (`240`), with HTML escaping applied on all HTML exports (`TechnologyExporter.to_html`).
