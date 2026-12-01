# ReconX Stage 35 — JSON Schema Support Report

## 1. Draft Detection & Support Matrix

Standalone JSON Schema documents are enabled via `enable_json_schema` (default `True`) and detected cleanly in `detect_format_from_dict`:
- **Draft 4** (`draft-04`): `SpecFormat.JSON_SCHEMA_DRAFT_04` (`id`, `definitions`)
- **Draft 6** (`draft-06`): `SpecFormat.JSON_SCHEMA_DRAFT_06` (`$id`, `definitions`)
- **Draft 7** (`draft-07`): `SpecFormat.JSON_SCHEMA_DRAFT_07` (`$id`, `definitions`)
- **Draft 2019-09** (`draft/2019-09`): `SpecFormat.JSON_SCHEMA_DRAFT_2019_09` (`$id`, `$defs` / `definitions`)
- **Draft 2020-12** (`draft/2020-12`): `SpecFormat.JSON_SCHEMA_DRAFT_2020_12` (`$id`, `$defs` / `definitions`)
- **Generic Schema without `$schema`**: `SpecFormat.JSON_SCHEMA_UNKNOWN` when `$defs`, `definitions`, or typed `properties` appear cleanly.

## 2. Extracted Intelligence

`SpecParserEngine._normalize_json_schema` extracts:
- Top-level `$schema`, `$id`/`id`, `title`, `description`, `type` (single string or type union list), `required`, `properties`, and composition (`allOf`/`anyOf`/`oneOf`/`not`).
- Root schema recorded as `NormalizedComponent(component_kind="root_json_schema", json_pointer="#")`.
- Nested `$defs/*` and `definitions/*` entries normalized as `NormalizedComponent(component_kind="json_schema_definition")` with reference hit counts tracked across internal `$ref` pointers.
- Internal `#/$defs/...` and `#/definitions/...` resolved safely via `BoundedRefResolver` without relying on missing third-party validators.
