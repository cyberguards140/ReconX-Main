# ReconX Stage 40 — Performance & Memory Benchmark Report

**Benchmark Harness:** [test_stage40_real_measured_scale_and_memory_benchmarks](file:///data/home/Downloads/ReconX/tests/unit/test_stage40_security_and_scale.py#L140-L271) (`time.perf_counter()` + `tracemalloc`)  
**Transport Mode:** Deterministic local mock transport isolating ReconX framework, SQLite persistence, vault crypto, cache, planner, correlator & normalization overhead.

---

## 1. Real Measured Benchmark Results (`S40_BENCH_JSON` from Verified Run `task-3738`)
| Benchmark Scenario | Elapsed Time (`ms`) | Peak Traced Memory (`KB`) | Notes |
|---|---|---|---|
| `single_provider_dns` (`google_dns`) | `42.03 ms` | `435.7 KB` | End-to-end plan + mock HTTPS request + normalize + evidence + snapshot + SQLite persist |
| `cache_hit_repeat` (`google_dns`) | `16.59 ms` | `174.9 KB` | **2.53x faster** and **60% less peak memory**; 0 HTTP requests |
| `large_250_ct_normalization` (`crtsh`, `250` rows) | `2,748.34 ms` | `2,406.4 KB` | Full normalization, evidence linking, native correlation, digest & SQLite commit for 250 certs |
| `multi_provider_subdomain_fanout` (`6` concurrent providers) | `1,159.77 ms` | `1,647.1 KB` | Bounded async execution across `crtsh`, `hackertarget`, `threatminer`, `alienvault_otx`, `urlscan`, `securitytrails` |
| `auth_401_fail_fast` (`securitytrails`) | `61.84 ms` | `330.1 KB` | Single attempt (`attempts == 1`), zero retries, secret masking + health update |
| `timeout_partial_isolation` (`google_dns` + `cloudflare_doh`) | `16.19 ms` | `171.7 KB` | Timeout on `cloudflare_doh` isolated cleanly without failing `google_dns` |
| `quota_exhausted_skip` (`hackertarget` pre-flight plan) | `1.72 ms` | `165.8 KB` | Sub-2ms dry-run planner rejection before any network I/O |
| `cancel_session_roundtrip` (`250`-row session) | `44.69 ms` | `343.4 KB` | Instant cooperative cancellation flag + DB status update |

## 2. Observations & Scaling Bounds
- Cache hits cut execution latency by ~60% and eliminate upstream API quota consumption.
- Peak Python heap allocation even under 250 CT certificates remained under `2.5 MB`, suitable for personal workstation & local-first server deployments.
- Network RTT from real live internet APIs depends strictly on external provider response latency and enforced rate-limit pacing (e.g., VirusTotal 4 rpm free tier), bounded safely via `request_timeout_seconds` & `max_concurrency`.
