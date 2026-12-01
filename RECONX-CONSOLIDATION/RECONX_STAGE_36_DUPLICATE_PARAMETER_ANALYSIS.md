# ReconX Stage 36 — Duplicate & Repeated Parameter Analysis

## 1. Duplicate Handling Modes (`DuplicateHandlingPolicy`)

Stage 36 avoids blind deduplication that would hide parameter pollution or repeated-key array idioms:

- **`preserve_all_occurrences` (default)**: Every repeated occurrence (`dup=first&dup=second`, `tag=1&tag=2`) increments `ParameterRecord.occurrence_count`, creates its own `ParameterOccurrence` with exact `occurrence_index`, and stores an ordered `QueryStringStructure` row recording the URL-local `duplicate_count` (`2`).
- **`flag_repeated`**: Tracks identical grouping behavior while preserving every duplicate occurrence entry and surfacing repetition count explicitly.
- **`dedup_identical`**: Consolidates identical occurrences (matching `original_encoded_name` + `has_empty_value` or matching source stage/location) into a single `ParameterOccurrence` item for compact reporting while preserving accurate `occurrence_count`.

## 2. Grouping Key Consistency Fix

During unit verification (`test_query_decoding_unicode_and_case_policies`), an initial bug in `QueryStringAnalyzer.analyze_url` computed `group_key = f"{comp_key}::{struct_path}"`, which prevented `UserId` and `userid` from consolidating under `CASE_INSENSITIVE_KEY` because `struct_path` stayed mixed-case. Updating `group_key` to `f"{comp_key}::{struct_path.lower()}"` under `CASE_INSENSITIVE_KEY` ensured accurate consolidation while keeping `UserId` as preserved `original_name` and splitting cleanly under `CASE_SENSITIVE`.
