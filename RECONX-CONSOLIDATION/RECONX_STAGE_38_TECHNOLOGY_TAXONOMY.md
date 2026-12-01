# ReconX Stage 38 — Technology Taxonomy

## 1. Implemented Taxonomy (`TechCategory` Enum)

Defined in `src/reconx/core/tech_intel/models.py` (`TechCategory`):

| Enum Member | Description | Built-in Rules | Canonical Catalogue Entries |
|---|---|---:|---:|
| `web_server` | Origin HTTP web servers (Nginx, OpenResty, Apache, IIS, Caddy, LiteSpeed) | 8 | 6 |
| `reverse_proxy` | Edge proxies & caches (Envoy, HAProxy, Traefik, Varnish) | 5 | 4 |
| `frontend_framework` | Client/SSR frameworks (React, Next.js, Vue.js, Nuxt, Angular, Svelte, SvelteKit, Astro, Gatsby, Remix) | 17 | 12 |
| `js_library` | JavaScript utility & HTTP client libraries (jQuery, Axios, Lodash, Moment, Day.js, Redux, Zustand, RxJS) | 9 | 10 |
| `css_ui_framework` | UI/CSS systems (Tailwind CSS, Bootstrap, Bulma, Foundation, Material UI, Chakra UI, Ant Design) | 7 | 8 |
| `backend_framework` | Backend frameworks & ASGI/WSGI stacks (Express, NestJS, Fastify, Django, Flask, FastAPI, Uvicorn, Laravel, Symfony, Rails, ASP.NET, Spring Boot, Phoenix) | 16 | 16 |
| `cms_platform` | Content & commerce platforms (WordPress, Drupal, Joomla, Shopify, Ghost, Strapi) | 8 | 8 |
| `build_tool_bundler` | Asset bundlers & compilers (Webpack, Vite, Rollup, esbuild, Parcel, Turbopack) | 6 | 8 |
| `api_technology` | API protocols & schema surfaces (GraphQL, gRPC, WebSocket, Server-Sent Events, OpenAPI / Swagger UI) | 6 | 6 |
| `auth_identity` | Identity & SSO stacks (OAuth 2.0, OpenID Connect, Keycloak, Auth0, Okta, Firebase Auth) | 8 | 8 |
| `database_storage` | Explicit-signal databases & stores (PostgreSQL, MySQL, Redis, MongoDB, Elasticsearch, Amazon S3) | 6 | 9 |
| `cdn_hosting_edge` | Conservatively correlated CDN/PaaS providers (Cloudflare, AWS CloudFront, Fastly, Akamai, Vercel, Netlify) | 7 | 8 |
| `analytics_monitoring` | Third-party analytics & observability (Google Analytics, GTM, Sentry, Datadog, New Relic, Segment) | 7 | 7 |
| `language_runtime` | Programming runtimes & languages (PHP, Python, Java, TypeScript, Go, Node.js) | 7 | 12 |
| `unknown_unclassified` | Retained unrecognized technology indicators when `enable_unknown_retention=True` | — | Dynamic |
| **Total** | **14 Active Categories + 1 Unknown Classification Bucket** | **117** | **122** |

## 2. Classification Safeguards
- Third-party analytics/monitoring and external SaaS auth providers are tagged `is_third_party=True` (`TechScopeLevel.THIRD_PARTY_INTEGRATION`).
- Database technologies (`PostgreSQL`, `MySQL`, `Redis`, `MongoDB`, etc.) are ONLY matched from explicit error messages, headers, or service banners—never guessed from backend framework defaults.
