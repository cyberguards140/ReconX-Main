# ReconX Stage 35 — Configuration Profiles Report

Stage 35 exposes 6 authoritative configuration profiles (`STAGE35_PROFILES` in `src/reconx/core/api_schema/catalogue.py`), queryable via `reconx api-schema profiles` and `GET /api/v1/api-schema/profiles`:

| Profile ID | Retrieval | Candidate Probing | Private Network | Primary Intended Workflow |
|---|---|---|---|---|
| `passive_local` | `False` | `False` | `False` | Default offline-first local import, validation, correlation, and snapshots |
| `evidence_correlate` | `False` | `False` | `False` | Passive ingestion of Stage 24/25/27/30/33/34 evidence & topology projection |
| `authorized_url_fetch` | `True` | `False` | `False` | Controlled GET/HEAD retrieval of explicitly provided authorized spec URLs |
| `authorized_candidate_discovery` | `True` | `True` | `False` | Bounded opt-in GET discovery across `STAGE35_CANDIDATE_PATHS` |
| `deep_schema_audit` | `True` | `False` | `False` | Deep internal `$ref` analysis, external server inventory, snapshots, and diffing |
| `lab_isolated` | `True` | `True` | `True` | Authorized internal testbed CIDRs (cloud metadata IPs still strictly blocked) |

All profiles default `enable_secret_redaction=True` and `enable_external_ref_resolution=False`.
