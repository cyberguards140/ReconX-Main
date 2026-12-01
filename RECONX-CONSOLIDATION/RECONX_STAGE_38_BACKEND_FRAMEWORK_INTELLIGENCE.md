# ReconX Stage 38 — Backend Framework Intelligence

## 1. Supported Backend Frameworks & Gateways (`16` Rules, `16` Catalogue Entries)

Controlled by `enable_backend_framework_detection` (`--detect-backend / --no-detect-backend`):

- **Node.js / JS Ecosystem**: `Express` (`X-Powered-By: Express`), `NestJS`, `Fastify`.
- **Python Ecosystem**: `Django` (`csrftoken` cookie + `csrfmiddlewaretoken` HTML corroboration), `Flask` (`Server: Werkzeug/...`), `FastAPI` (Stage 35 OpenAPI `FastAPI` title / Swagger markers), `Uvicorn`, `Gunicorn`.
- **PHP, Ruby, JVM, Elixir, .NET**: `Laravel` (`laravel_session` cookie), `Symfony` (`x-debug-token`), `Ruby on Rails` (`csrf-param` meta tag, weak `x-runtime` signal), `Spring Boot` (`x-application-context`, `Whitelabel Error Page`), `ASP.NET Core` (`X-Powered-By`), `Phoenix` (`_phoenix_key` cookie).

## 2. False-Positive Caution Notes
Ambiguous indicators like `csrftoken` (`be.django.cookie`), `Werkzeug` (`be.flask.header`), and `X-Runtime` (`be.rails.cookie`) include explicit `false_positive_notes` and reduced default weights (`0.55–0.75`) so single weak signals are never misclassified as `confirmed_explicit`.
