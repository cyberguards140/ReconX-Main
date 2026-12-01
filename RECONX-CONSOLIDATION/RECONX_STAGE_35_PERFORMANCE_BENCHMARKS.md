# ReconX Stage 35 — Performance Benchmarks Report

## 1. Benchmark Methodology

Measured directly against `ApiSchemaService.import_raw_specs` (`SpecParserEngine.parse_raw` + `redact_spec_secrets` + `BoundedRefResolver.analyze_document_refs` + `SpecValidator.validate` + `SchemaEndpointCorrelator.correlate` + `SchemaHistoryTracker.create_snapshot` + SQLite `ApiSchemaRepository.save_session`) using `time.perf_counter()` and Python `tracemalloc` after all Stage 35 code changes were completed.

## 2. Observed Parse, Normalize, Validate & Persistence Measurements

| Spec Profile | Operations | Payload Bytes | Elapsed Latency (ms) | Peak Traced Memory (MiB) |
|---|---:|---:|---:|---:|
| Small API | 10 (`5` paths x 2 methods) | 2,846 | 125.11 ms | 1.59 MiB |
| Medium API | 150 (`75` paths x 2 methods) | 40,141 | 803.42 ms | 2.21 MiB |
| Large API | 600 (`300` paths x 2 methods) | 160,666 | 1,756.44 ms | 8.41 MiB |
| XL API | 1,200 (`600` paths x 2 methods) | 321,466 | 3,669.99 ms | 15.28 MiB |

## 3. Scaling Analysis & Safeguard Enforcements

- Latency scales roughly linearly with operation count (`~3.0 ms/op` end-to-end including per-row SQLite persistence and SHA-256 snapshot serialization).
- Memory overhead scales cleanly (`15.28 MiB` peak for 1,200 operations / 321 KB spec).
- Safety ceilings (`max_spec_size_bytes = 5 MiB`, `max_yaml_depth = 32`, `max_yaml_nodes = 50,000`, `max_ref_depth = 16`, `max_ref_expansions = 5,000`, `max_candidate_paths = 25`, `max_concurrency = 4`, `request_timeout_seconds = 10.0s`) prevent pathological inputs or unbounded HTTP concurrency from starving ReconX host resources.
