# ReconX Stage 39 — Performance Benchmark Report

**Source:** [test_stage39_security_and_scale.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage39_security_and_scale.py) (`test_stage39_scale_and_memory_benchmark`)

## 1. Benchmark Configuration & Measurement Method
Real wall-clock timing (`time.perf_counter()`) and Python heap allocation peak (`tracemalloc.get_traced_memory()`) measured directly in pytest over:
- **Target Scope:** `300` unique domains/subdomains
- **Input Volume:** `300` DNS/CNAME/A records, `300` IP/ASN records, `300` HTTP response records (`900` raw inputs + Stage 15 dataset matching + Stage 22 graph projection + SQLite persistence across `12` tables)

## 2. Measured Observed Results (`task-3333`)
```text
[STAGE39_BENCHMARK] elapsed=0.922s peak_mem=11.82MB classifications=750 dns_chains=300 asn_ips=300
```
- **Elapsed Wall Time:** **`0.922` seconds** (threshold `< 15.0s`)
- **Peak Traced Memory:** **`11.82` MB** (threshold `< 256.0 MB`)
- **Output Volume Persisted:** `750` classifications, `300` DNS/CNAME chain records, `300` ASN/IP records + SHA-256 snapshot + bounded Stage 22 graph projection.

## 3. Limitations
- Benchmark measures CPU/memory of local correlation, regex matching, deduplication, graph projection, and SQLite FK writes; excludes external network DNS/HTTP latency (offline passive pipeline).
