# STAGE 42 — Authenticated REST API Integration (`/api/v1/tool-health`)

**Router:** [api/routes/tool_health.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/tool_health.py) (`307` lines)  
**Registration:** [api/main.py](file:///data/home/Downloads/ReconX/src/reconx/api/main.py) mounted on `/api/v1/tool-health` & `/api/tool-health` (`46` OpenAPI routes verified).

---

## 1. Auth & Route Inventory (23 Canonical Endpoints x 2 Prefix Mounts = 46 Paths)

| Method & Path (`/api/v1/tool-health/...`) | Auth Dependency | Purpose |
|---|---|---|
| `GET /profiles` | `get_current_user` | Return Stage 42 profiles, `tool_health` 52-param schema & locked guards |
| `GET /overview` | `get_current_user` | Latest session metrics, breakdowns & host summary (auto-baselines if empty) |
| `GET /inventory` | `get_current_user` | Filterable unified 72-tool inventory (`category`, `tool_type`, `search`) |
| `GET /tools/{tool_id}` | `get_current_user` | Single tool catalog entry, persistent config & latest 12-dimension inspection |
| `GET /tools/{tool_id}/discover` | `get_current_user` | Live multi-path executable candidate discovery for one tool |
| `POST /tools/{tool_id}/configure` | `require_operator` | Persist `selected_executable_path`, `user_enabled`, custom search paths |
| `POST /tools/{tool_id}/check-parameters` | `get_current_user` | Version-specific parameter validation against detected or supplied version |
| `POST /check` | `require_operator` | Execute scoped or full async 12-dimension audit (`dry_run`, overrides) |
| `POST /dry-run` | `require_operator` | Plan discovery & checks cleanly without spawning processes or network requests |
| `GET /sessions` | `get_current_user` | List historical Stage 42 sessions |
| `GET /sessions/{session_id}` | `get_current_user` | Fetch full persisted `ToolHealthSession` bundle |
| `POST /sessions/{session_id}/cancel` | `require_operator` | Cancel active session cleanly |
| `GET /sessions/{session_id}/export` | `get_current_user` | Stream redacted `json`, `markdown`, `html`, or `csv` (`nosniff`, attachment) |
| `GET /versions` | `get_current_user` | Normalized versions table from latest/selected session |
| `GET /compatibility` | `get_current_user` | Adapter compatibility & flag warnings view |
| `GET /capabilities` | `get_current_user` | 6-axis `tool_supports` vs `adapter_implements` vs `currently_executable` |
| `GET /dependencies` | `get_current_user` | Runtime, library & CA trust audit results |
| `GET /providers` | `get_current_user` | Stage 40/41 provider health, auth state & quotas |
| `GET /updates` | `get_current_user` | Update state, Stage 41 EOL context & manual guidance |
| `GET /releases/{tool_id}` | `get_current_user` | Release metadata source & manual command guidance for one tool |
| `GET /unsupported` | `get_current_user` | Incompatible, unsupported & policy-retired entries |
| `POST /diff` | `get_current_user` | Ambiguity-safe longitudinal diff (`baseline_session_id`, `current_session_id`) |
| `POST /auto-update` | `require_operator` | **Explicit `403 Forbidden` enforcement** verifying `NO_AUTO_UPDATE_POLICY` |
