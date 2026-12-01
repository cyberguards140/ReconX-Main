# STAGE 43 — URL, Web Origin & Resource Normalization

**Safeguards Verified in `test_stage43_web_url_api_js_tech_tool_provider_normalizers`:**

- **Scheme Sensitivity:** `http://` and `https://` NEVER merge silently; scheme-less inputs (`api.example.com/users`) trigger `NormalizationStatus.AMBIGUOUS` rather than fabricating `http://`.
- **Port Preservation:** Only exact protocol default ports (`:80` on `http`/`ws`, `:443` on `https`/`wss`) collapse cleanly; non-standard ports (`:8443`, `:8080`) remain explicitly keyed.
- **Path Normalization:** Redundant slashes collapse (`//users///list/` -> `/users/list`), IDNA hostnames normalize lowercase, dot-segments resolve safely via `posixpath.normpath`.
- **Query Parameter & Secret Safety:** All query parameter *names* sort deterministically and stay in canonical identity (`?page=2&token=...`), while sensitive parameter *values* (`token`, `apikey`, `secret`, `password`, `auth`, `jwt`, `bearer`) scrub to `[REDACTED]`.
- **Meaningful SPA Fragment Preservation:** Hash routes (`#/profile`, `#!/admin`) remain intact when `preserve_url_fragment_when_meaningful=True`.
