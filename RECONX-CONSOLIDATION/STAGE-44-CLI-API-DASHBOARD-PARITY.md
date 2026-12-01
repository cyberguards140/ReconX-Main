# STAGE 44 — CLI / API / Dashboard V2 Parity Matrix

| Capability | CLI (`reconx correlation ...`) | REST API (`/api/v1/correlation/...`) | Dashboard V2 (`#view-correlation`) |
|---|---|---|---|
| Overview KPIs | `overview` | `GET /overview` | KPI Ribbon (`#stage44KpiRow`) |
| Profiles & Params | `profiles` | `GET /profiles` | Profile dropdown + `Rules & Config` |
| Rules Inventory & Toggle | `rules` | `GET /rules`, `POST /rules/{id}/configure` | Rule badges + param toggles |
| Run / Targeted / Dry-Run | `run` (`--target/--entity/--application/--dry-run`) | `POST /run` | `Run Correlation`, `Preview Candidates`, Focus input |
| Relationship Explorer | `list` | `GET /relationships` | Filter bar + Explorer table |
| Evidence & Confidence Detail | `inspect <id>` | `GET /relationships/{id}`, `/evidence` | `Inspect` detail drawer |
| Bounded Graph View | `graph --seed --depth` | `GET /graph`, `POST /graph/expand` | `Interactive Graph` + `Expand Target` |
| App / Infra / Cross-App Views | Covered via `list` / API | `GET /views/application`, `/infrastructure`, `/cross-application` | `App View`, `Infra & Cross-App` tabs |
| Conflicts & Resolution | `conflicts`, `resolve-conflict` | `GET /conflicts`, `/conflicts/{id}`, `POST /resolve` | `Conflicts` tab + Resolve buttons |
| Historical & Snapshots | `history --compare` | `GET /history`, `/history/compare` | `History & Jobs` tab |
| Jobs & Cancel | `jobs`, `cancel <job_id>` | `GET /jobs`, `/jobs/{id}`, `POST /cancel` | `Cancel Job` + Jobs summary |
| Redacted Reports Export | `export --fmt --out` | `GET /export` | Export format dropdown + `Export` |
