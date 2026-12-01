# ReconX Stage 36 — Parameter Location Classification Report

## 1. Location Taxonomy & Source Mapping

| Canonical `ParameterLocation` | Authoritative Sources |
|---|---|
| `PATH` | Stage 35 `in: path`, Stage 34 path params, Stage 33 `PATH_PLACEHOLDER`, URL `{id}` / `:id` / `<id>` / `${id}` extraction |
| `QUERY` | Stage 35 `in: query`, Stage 34 query params, Stage 33 `QUERY`, `URLSearchParams`, Stage 25/27 crawl & archive query strings, Stage 24 HTTP URLs |
| `HEADER` | Stage 35 `in: header`, Stage 33 `HEADER`, `fetch`/`axios` `headers:{...}`, Stage 24 `HttpResponseObservation.headers` |
| `COOKIE` | Stage 35 `in: cookie`, Stage 24 `HttpResponseObservation.cookies` (`CookieMetadata`) |
| `REQUEST_BODY` | Stage 35 `requestBody` schemas & Swagger 2 `in: body`, Stage 33 `BODY_FIELD`, `axios`/`fetch` `data:{...}`, imported JSON & safe XML payloads |
| `RESPONSE_BODY` | Supported structurally via `BodyPropertyExtractor(..., location=ParameterLocation.RESPONSE_BODY)` |
| `FORM_FIELD` | Stage 35 `in: formData`, Stage 25 `FormMetadata.inputs`, Stage 30 `ApplicationForm.fields`, JS `FormData.append/set` |
| `GRAPHQL_VARIABLE` | Static GraphQL `$var: Type` operation variable declarations (`operation.$var`) |
| `GRAPHQL_ARGUMENT` | Static GraphQL field argument usage (`field(arg: val)`) |
| `UNKNOWN` | Unmapped/ambiguous locations retained explicitly without guessing (`enable_unknown_classification=True`) |

Every record also keeps `original_location` (e.g. `js_urlsearchparams`, `html_form`, `application/json`, `cookie`) alongside canonical `location`. Divergent locations across sources on the same `(host, endpoint_path, param_name)` produce explicit `ParameterConflictKind.LOCATION_CONFLICT` records rather than silent merging.
