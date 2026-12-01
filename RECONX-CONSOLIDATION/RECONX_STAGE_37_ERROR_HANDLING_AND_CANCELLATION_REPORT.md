# ReconX Stage 37 — Error Handling & Cancellation Report

## 1. Cooperative Cancellation
- `AppCommunicationService.cancel_session(session_id)` marks `session_id` in `_cancelled`, sets `sess.cancelled = True`, `sess.status = "cancelled"`, stamps `completed_at`, and persists state cleanly via `_persist_safe`.
- `StageCommunicationIngestor.collect_all` checks `is_cancelled()` at asset/source loop boundaries when `allow_cancellation` is enabled.
- Verified end-to-end across service unit tests, REST API `POST /sessions/{id}/cancel`, and CLI `reconx app-comm cancel`.

## 2. Deterministic Validation & Failure Surfaces
- Invalid profile names raise `ValueError` (mapped to HTTP `400 Bad Request` and CLI non-zero exit).
- Missing session or snapshot IDs return explicit `404 Not Found` (REST) or exit code `1` (CLI).
- Master switch OFF (`enable_relationship_mapping=False`) produces `status="disabled"` cleanly with an explicit warning instead of crashing or emitting phantom links.
- Dashboard V2 surfaces HTTP `401`, network failures, empty states, and cancelled sessions visibly in `#stage37CommSummary` and `#stage37WarningsBanner`.
