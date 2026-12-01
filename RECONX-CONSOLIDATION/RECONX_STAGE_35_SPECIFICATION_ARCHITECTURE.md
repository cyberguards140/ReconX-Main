# ReconX Stage 35 — Specification Intelligence Architecture

## 1. Workflow & Subsystem Position

Stage 35 extends ReconX's local-first pipeline (`Discover → Collect → Normalize → Correlate → Understand → Compare → Preserve Evidence → Report`) without altering Stages 1–34 runtime contracts or introducing distributed brokers/queues.

```
Stages 24/25/27/30/33/34 + Local Files + Authorized Spec URLs
                         │
                         ▼
        [Discovery & SafeRetriever (discovery.py)]
        (Passive by default; per-hop SSRF/DNS gate)
                         │
                         ▼
     [Security & Bounded Loader (security.py)]
     (Size/depth/node limits, SafeLoader, Secret Redaction)
                         │
                         ▼
      [Format Registry & Normalizer (parsers.py)]
      (OAS 3.0/3.1/3.2, Swagger 2.0, JSON Schema 4..2020-12)
                         │
          ┌──────────────┴──────────────┐
          ▼                             ▼
[BoundedRefResolver (ref_resolver.py)] [SpecValidator (validator.py)]
          └──────────────┬──────────────┘
                         │
                         ▼
      [Cross-Stage Correlator (correlator.py)]
      (Matched / Method Conflict / Ambiguous / Undocumented)
                         │
         ┌───────────────┼───────────────┐
         ▼               ▼               ▼
  [Graph Adapter] [Snapshot History] [SQLite Repo]
  (graph.py)      (history.py)       (persistence.py / p400_26)
                         │
         ┌───────────────┼───────────────┐
         ▼               ▼               ▼
     [Typer CLI]   [FastAPI Auth API] [Dashboard V2]
```

## 2. Package Layout (`src/reconx/core/api_schema/`)

- `models.py`: Strict Pydantic V2 contracts (`SpecFormat`, `SpecFormatFamily`, `SpecValidationStatus`, `CorrelationClassification`, `NormalizedSpecDocument`, `NormalizedOperation`, `SchemaSnapshot`, `SchemaDiffReport`, `ApiSchemaConfig`, `ResolvedFlag`).
- `catalogue.py`: 34 parameters (21 explicit ON/OFF booleans + 13 scalar/enum/list bounds), 6 operational profiles, 27 candidate paths, tri-state resolver `resolve_stage35_config`, lazy `parameter_registry` subsystem registration.
- `security.py`: `validate_local_import_path`, `validate_retrieval_url` (reusing `reconx.core.scope` & `reconx.core.utils.http_client`), `safe_load_yaml_bounded`, `safe_load_json_bounded`, `redact_spec_secrets`.
- `ref_resolver.py`: `BoundedRefResolver`, RFC 6901 `resolve_json_pointer`, cycle/depth/expansion guards, external `$ref` blocking.
- `validator.py`: `SpecValidator` preserving partial documents and distinguishing valid/warnings/partial/invalid/unsupported/failed states.
- `parsers.py`: `SpecParserEngine` with non-coercive version detection and normalization adapters.
- `discovery.py`: Passive cross-stage signal aggregator + SSRF/DNS-rebinding-hardened GET `SafeSpecRetriever`.
- `correlator.py`: Conservative `SchemaEndpointCorrelator` computing exact/normalized/template/mismatch/ambiguous/undocumented classifications and coverage metrics.
- `graph.py`: `SchemaGraphAdapter` projecting specs, schemes, operations, and JS links into `topology_service`.
- `history.py`: `SchemaHistoryTracker` generating SHA-256 immutable snapshots and semantic change diffs.
- `persistence.py`: SQLAlchemy Core repository over 14 indexed SQLite tables.
- `exporter.py`: HTML-escaped, secret-redacted `json`, `markdown`, `html`, and `csv` exporters.
- `service.py`: Central singleton `api_schema_service` supporting incremental import and session cancellation.
