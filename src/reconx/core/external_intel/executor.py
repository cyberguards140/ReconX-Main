"""
ReconX Stage 40 — Bounded, Async-Compatible External Intelligence Execution Engine.

Executes planned provider queries with:
- Pluggable mock/test HTTP transport (`http_fetcher`) alongside real bounded `httpx` support.
- Per-provider partial failure isolation (one failure never aborts healthy providers).
- Non-retry of 401/403 authentication errors and cost-bearing requests (`no_cost_retries_only`).
- Response-byte ceiling, cancellation checkpoints, exponential backoff, & secret-safe error masking.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import random
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from reconx.core.external_intel.cache import ExternalIntelCache
from reconx.core.external_intel.models import (
    CacheRetentionPolicy,
    ExternalEvidenceRecord,
    ExternalIntelConfig,
    ExternalIntelResult,
    ProviderHealthState,
    QueryExecutionRecord,
    QueryPlan,
    QueryPlanItem,
    QueryType,
)
from reconx.core.external_intel.providers.base import ProviderHttpRequest
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault
from reconx.core.external_intel.security import redact_secrets_from_text


# Synchronous or async callback signature:
# fetcher(provider_id, req: ProviderHttpRequest, timeout_sec: float, max_bytes: int) -> (status_code, headers_dict, body_text)
HttpFetcherCallable = Callable[[str, ProviderHttpRequest, float, int], Tuple[int, Dict[str, str], str]]


async def _default_httpx_fetch(
    provider_id: str,
    req: ProviderHttpRequest,
    timeout_sec: float,
    max_bytes: int,
) -> Tuple[int, Dict[str, str], str]:
    async with httpx.AsyncClient(timeout=timeout_sec, follow_redirects=False) as client:
        resp = await client.request(
            method=req.method,
            url=req.url,
            headers=req.headers,
            json=req.json_body,
            data=req.data_body,
        )
        raw_bytes = resp.content[: max(1024, max_bytes)]
        body_text = raw_bytes.decode("utf-8", errors="replace")
        return resp.status_code, dict(resp.headers), body_text


class ExternalExecutionEngine:
    """Executes `QueryPlan` safely against cache, mock transports, or live documented APIs."""

    def __init__(
        self,
        registry: ExternalProviderRegistry,
        vault: LocalSecretVault,
        cache: ExternalIntelCache,
        quota_mgr: QuotaRateLimitManager,
    ) -> None:
        self.registry = registry
        self.vault = vault
        self.cache = cache
        self.quota_mgr = quota_mgr

    async def execute_plan(
        self,
        *,
        session_id: str,
        plan: QueryPlan,
        normalized_identifier: str,
        config: ExternalIntelConfig,
        http_fetcher: Optional[HttpFetcherCallable] = None,
        is_cancelled: Optional[Callable[[], bool]] = None,
    ) -> Tuple[List[QueryExecutionRecord], List[ExternalIntelResult], List[ExternalEvidenceRecord], List[str]]:
        _cancelled = is_cancelled or (lambda: False)
        executions: List[QueryExecutionRecord] = []
        results: List[ExternalIntelResult] = []
        evidence: List[ExternalEvidenceRecord] = []
        warnings: List[str] = []

        selected_items = [it for it in plan.items if it.selected]
        if config.dry_run or not selected_items:
            for it in plan.items:
                if not it.selected and it.skip_reason:
                    executions.append(
                        QueryExecutionRecord(
                            session_id=session_id,
                            provider_id=it.provider_id,
                            query_type=plan.query_type,
                            query_value=normalized_identifier,
                            status="skipped",
                            error_message=redact_secrets_from_text(it.skip_reason),
                        )
                    )
            return executions, results, evidence, warnings

        sem = asyncio.Semaphore(max(1, min(config.max_concurrency, 16)))

        async def _run_item(item: QueryPlanItem) -> None:
            async with sem:
                if _cancelled() and config.allow_cancellation is not False:
                    executions.append(
                        QueryExecutionRecord(
                            session_id=session_id,
                            provider_id=item.provider_id,
                            query_type=plan.query_type,
                            query_value=normalized_identifier,
                            status="cancelled",
                        )
                    )
                    return

                prof = self.registry.get_profile(item.provider_id)
                adapter = self.registry.get_adapter(item.provider_id)
                if not prof or not adapter:
                    return

                extra_secrets: List[str] = []
                secret_fields, _ = self.vault.resolve_secret_fields(item.provider_id)
                if secret_fields:
                    extra_secrets.extend(secret_fields.values())

                # 1. Cache lookup
                if config.enable_cache is not False and not config.force_refresh:
                    hit_entry, hit_state = self.cache.lookup(
                        item.provider_id,
                        plan.query_type,
                        normalized_identifier,
                        force_refresh=False,
                        allow_stale=(config.stale_result_policy == "flag_and_retain"),
                    )
                    if hit_entry is not None and hit_state in ("hit", "stale"):
                        norm_list = adapter.normalize_results(
                            hit_entry.payload.get("parsed"),
                            query_type=plan.query_type,
                            query_identifier=normalized_identifier,
                            session_id=session_id,
                            max_results=config.max_results_per_provider,
                        )
                        for r in norm_list:
                            r.cache_status = hit_state
                            r.expires_at = hit_entry.expires_at
                            results.append(r)
                            evidence.append(
                                ExternalEvidenceRecord(
                                    session_id=session_id,
                                    result_id=r.result_id,
                                    provider_id=prof.provider_id,
                                    source_category=prof.primary_category,
                                    query_summary=f"{plan.query_type.value}:{normalized_identifier}",
                                    raw_reference=hit_entry.cache_key,
                                    raw_retained_excerpt=(
                                        redact_secrets_from_text(str(hit_entry.payload.get("parsed"))[:400], extra_secrets)
                                        if config.store_raw_response_where_permitted is not False
                                        else None
                                    ),
                                    retention_policy=prof.retention_policy,
                                )
                            )
                        executions.append(
                            QueryExecutionRecord(
                                session_id=session_id,
                                provider_id=prof.provider_id,
                                query_type=plan.query_type,
                                query_value=normalized_identifier,
                                status="cached",
                                cache_hit=True,
                                http_status=200,
                                latency_ms=0.2,
                            )
                        )
                        return

                # 2. Live or mock execution with bounded pagination & safe retries
                cap = adapter.get_capability(plan.query_type)
                cost = cap.estimated_credit_cost if cap else 1
                is_cost_bearing = cost > 1 or prof.requires_subscription
                max_attempts = (
                    1
                    if (config.enable_retries is False or (config.no_cost_retries_only is not False and is_cost_bearing))
                    else max(1, min(config.max_retries + 1, 5))
                )

                t0 = time.perf_counter()
                all_parsed: List[Any] = []
                last_status: Optional[int] = None
                last_headers: Dict[str, str] = {}
                last_err: Optional[str] = None
                attempts_used = 0
                pages = max(1, min(config.max_pages, 5)) if (cap and cap.supports_pagination and config.enable_pagination is not False) else 1

                for page_num in range(1, pages + 1):
                    if _cancelled() and config.allow_cancellation is not False:
                        break
                    req = adapter.build_request(
                        plan.query_type,
                        normalized_identifier,
                        secret_fields=secret_fields,
                        page=page_num,
                        page_size=config.page_size,
                        config_overrides=prof.config_overrides,
                    )

                    page_parsed = None
                    page_ok = False
                    for attempt in range(1, max_attempts + 1):
                        attempts_used += 1
                        self.quota_mgr.record_request_attempt(prof.provider_id, cost=cost)
                        try:
                            if http_fetcher is not None:
                                res = http_fetcher(
                                    prof.provider_id,
                                    req,
                                    config.request_timeout_seconds,
                                    config.max_response_bytes,
                                )
                                if asyncio.iscoroutine(res):
                                    st, hdrs, body = await res
                                else:
                                    st, hdrs, body = res
                            else:
                                st, hdrs, body = await _default_httpx_fetch(
                                    prof.provider_id,
                                    req,
                                    config.request_timeout_seconds,
                                    config.max_response_bytes,
                                )
                            last_status = st
                            last_headers = hdrs or {}
                            if len((body or "").encode("utf-8", errors="ignore")) > config.max_response_bytes:
                                raise ValueError(f"Provider response exceeded max_response_bytes ({config.max_response_bytes}).")

                            if st in (401, 403):
                                self.registry.mark_health(prof.provider_id, ProviderHealthState.AUTHENTICATION_FAILED, error=f"HTTP {st}")
                                self.quota_mgr.record_failure(prof.provider_id, status_code=st, headers=last_headers, enable_circuit_breaker=False)
                                last_err = f"Authentication failed (HTTP {st})"
                                break
                            if st == 429:
                                self.registry.mark_health(prof.provider_id, ProviderHealthState.RATE_LIMITED, error="HTTP 429 Too Many Requests")
                                self.quota_mgr.record_failure(prof.provider_id, status_code=429, headers=last_headers, cooldown_seconds=config.cooldown_seconds, enable_circuit_breaker=bool(config.enable_circuit_breaker is not False))
                                last_err = "Rate limited (HTTP 429)"
                                if attempt < max_attempts:
                                    await asyncio.sleep(min(1.0, config.backoff_base_seconds * attempt + random.uniform(0.0, 0.1)))
                                    continue
                                break
                            if st >= 500:
                                last_err = f"Provider server error HTTP {st}"
                                self.quota_mgr.record_failure(prof.provider_id, status_code=st, headers=last_headers, cooldown_seconds=config.cooldown_seconds, enable_circuit_breaker=bool(config.enable_circuit_breaker is not False))
                                if attempt < max_attempts:
                                    await asyncio.sleep(min(1.0, config.backoff_base_seconds * attempt))
                                    continue
                                break

                            page_parsed = adapter.parse_response(body, st)
                            page_ok = True
                            break
                        except Exception as exc:
                            last_err = redact_secrets_from_text(str(exc), extra_secrets)
                            self.quota_mgr.record_failure(prof.provider_id, status_code=last_status, cooldown_seconds=config.cooldown_seconds, enable_circuit_breaker=bool(config.enable_circuit_breaker is not False))
                            if "Malformed JSON" in last_err or "exceeded max_response_bytes" in last_err:
                                break
                            if attempt < max_attempts:
                                await asyncio.sleep(min(0.5, config.backoff_base_seconds * attempt))

                    if not page_ok:
                        break
                    all_parsed.append(page_parsed)
                    if not adapter.extract_next_cursor(page_parsed, page_num):
                        break

                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

                if all_parsed:
                    self.registry.mark_health(prof.provider_id, ProviderHealthState.HEALTHY)
                    self.quota_mgr.record_success(prof.provider_id, last_headers)

                    combined_payload = all_parsed[0] if len(all_parsed) == 1 else _merge_paginated(all_parsed)
                    if config.enable_cache is not False and prof.retention_policy != CacheRetentionPolicy.NO_RAW_RETENTION:
                        ttl = config.cache_duration_seconds or prof.default_cache_ttl_seconds
                        self.cache.store(
                            prof.provider_id,
                            plan.query_type,
                            normalized_identifier,
                            prof.primary_category,
                            {"parsed": combined_payload},
                            ttl_seconds=ttl,
                            retention_class=prof.retention_policy,
                            respect_retention=config.respect_provider_retention_limits is not False,
                        )

                    norm_list = (
                        adapter.normalize_results(
                            combined_payload,
                            query_type=plan.query_type,
                            query_identifier=normalized_identifier,
                            session_id=session_id,
                            max_results=config.max_results_per_provider,
                        )
                        if config.enable_response_normalization is not False
                        else []
                    )
                    for r in norm_list:
                        r.cache_status = "miss"
                        results.append(r)
                        evidence.append(
                            ExternalEvidenceRecord(
                                session_id=session_id,
                                result_id=r.result_id,
                                provider_id=prof.provider_id,
                                source_category=prof.primary_category,
                                query_summary=f"{plan.query_type.value}:{normalized_identifier}",
                                raw_reference=redact_secrets_from_text(req.url, extra_secrets),
                                raw_retained_excerpt=(
                                    redact_secrets_from_text(str(combined_payload)[:400], extra_secrets)
                                    if (
                                        config.store_raw_response_where_permitted is not False
                                        and prof.retention_policy != CacheRetentionPolicy.NO_RAW_RETENTION
                                    )
                                    else None
                                ),
                                retention_policy=prof.retention_policy,
                            )
                        )
                    executions.append(
                        QueryExecutionRecord(
                            session_id=session_id,
                            provider_id=prof.provider_id,
                            query_type=plan.query_type,
                            query_value=normalized_identifier,
                            status="completed",
                            cache_hit=False,
                            http_status=last_status,
                            latency_ms=latency_ms,
                            attempts=attempts_used,
                        )
                    )
                else:
                    # Handle stale fallback on outage cleanly if enabled
                    st_label = "auth_failed" if last_status in (401, 403) else ("rate_limited" if last_status == 429 else "failed")
                    if last_status not in (401, 403, 429):
                        self.registry.mark_health(prof.provider_id, ProviderHealthState.UNAVAILABLE, error=last_err)
                    if config.retain_stale_on_failure is not False and config.enable_cache is not False:
                        stale_entry, st_flag = self.cache.lookup(
                            prof.provider_id, plan.query_type, normalized_identifier, force_refresh=False, allow_stale=True
                        )
                        if stale_entry is not None and st_flag == "stale":
                            for r in adapter.normalize_results(
                                stale_entry.payload.get("parsed"),
                                query_type=plan.query_type,
                                query_identifier=normalized_identifier,
                                session_id=session_id,
                                max_results=config.max_results_per_provider,
                            ):
                                r.cache_status = "stale"
                                results.append(r)
                            warnings.append(f"Served stale cached data for '{prof.provider_id}' after error: {last_err}")

                    executions.append(
                        QueryExecutionRecord(
                            session_id=session_id,
                            provider_id=prof.provider_id,
                            query_type=plan.query_type,
                            query_value=normalized_identifier,
                            status=st_label,
                            http_status=last_status,
                            latency_ms=latency_ms,
                            attempts=attempts_used,
                            error_message=redact_secrets_from_text(last_err, extra_secrets),
                        )
                    )

        await asyncio.gather(*[_run_item(it) for it in selected_items])
        return executions, results, evidence, warnings


def _merge_paginated(pages: List[Any]) -> Any:
    if all(isinstance(p, list) for p in pages):
        merged = []
        for p in pages:
            merged.extend(p)
        return merged
    if all(isinstance(p, dict) for p in pages):
        base = dict(pages[0])
        for extra in pages[1:]:
            for k, v in extra.items():
                if isinstance(v, list) and isinstance(base.get(k), list):
                    base[k] = base[k] + v
        return base
    return pages[0]
