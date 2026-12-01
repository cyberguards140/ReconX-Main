# ReconX Stage 37 — Relative & Base URL Resolution Report

## 1. Deterministic Resolution Priority
When `enable_relative_url_resolution=True` and a call site references a relative path (e.g. `/users?page_size=25` or `orders/42`), `matcher.py` resolves candidates in strict precedence:
1. **Explicitly Linked Client `configured_base_url`** (e.g., `api = axios.create({ baseURL: API_ROOT })` where `API_ROOT = "https://api.shop.example.com/v1"` -> `https://api.shop.example.com/v1/users`). Assigned rule `"linked_client_base_url"` and classification `EXACT_BASE_URL_RESOLUTION`.
2. **Asset-Level Client `baseURL` Candidates** (when multiple clients appear in the same asset without explicit binding). If >1 distinct `baseURL` applies, `is_ambig_base=True` preserves ambiguity (`AMBIGUOUS_RELATIONSHIP` or `SELECT_HIGHEST_CONFIDENCE_FLAGGED`) instead of silently picking one!
3. **Application Origin Fallback** (`app.origin` / `app.base_url`), e.g. `https://app.example.com:8443` + `/api/v1/users` -> `https://app.example.com:8443/api/v1/users`.
4. **Disabled Mode (`enable_relative_url_resolution=False`)**: Marks `res_rule = "relative_unresolved"` with the originating application host/port preserved cleanly.

## 2. Leading-Slash Safety
`urljoin(b_url.rstrip("/") + "/", raw_ref.lstrip("/"))` ensures `baseURL: "https://api.shop.example.com/v1"` + `"/users"` preserves the `/v1` base path prefix (`/v1/users`) instead of resetting to root `/users`.
