"""
ReconX Stage 42 — External Provider Health Bridge Extending Stage 40 Registry, Vault & Quotas.
"""

from __future__ import annotations

import os
import time
from typing import Any, Callable, List, Optional

from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault
from reconx.core.external_intel.service import external_intel_service
from reconx.core.tech_lifecycle.providers import register_stage41_lifecycle_providers
from reconx.core.tool_health.models import ProviderHealthRecord
from reconx.core.tool_health.security import ScopeBoundaryViolationError, validate_outbound_provider_url

ProviderPingFn = Callable[[str, str], tuple[int, dict[str, str], str]]


class ProviderHealthInspector:
    """Assesses connectivity, auth state, quota/rate limits & latency without wasting paid quota."""

    @classmethod
    def inspect_all(
        cls,
        *,
        session_id: str = "",
        probe_live: bool = False,
        vault: Optional[LocalSecretVault] = None,
        quota: Optional[QuotaRateLimitManager] = None,
        http_pinger: Optional[ProviderPingFn] = None,
    ) -> List[ProviderHealthRecord]:
        reg = external_intel_service.registry
        register_stage41_lifecycle_providers(reg)
        v = vault or external_intel_service.vault
        q = quota or external_intel_service.quota_mgr

        records: List[ProviderHealthRecord] = []
        for prof in reg.list_profiles():
            pid = prof.provider_id
            enabled = bool(prof.enabled)
            req_auth = bool(prof.requires_credentials)
            has_cred = False
            if req_auth:
                try:
                    secret_fields, _ = v.resolve_secret_fields(pid)
                    has_cred = bool(secret_fields)
                except Exception:
                    has_cred = any(os.environ.get(h) for h in prof.env_var_hints)

            if not req_auth:
                auth_state = "not_required"
            elif has_cred:
                auth_state = "configured"
            else:
                auth_state = "auth_required"

            q_rec = q.ensure_provider(
                pid,
                rpm_limit=prof.default_rpm_limit,
                daily_limit=prof.default_daily_limit,
                monthly_limit=prof.default_monthly_limit,
            )
            if q_rec.circuit_state == "open" or q_rec.manual_paused:
                rl_state = "rate_limited"
            else:
                rl_state = "ok"
            remaining = q_rec.remaining_reported
            if remaining is None and q_rec.daily_limit:
                remaining = max(0, q_rec.daily_limit - q_rec.requests_made_day)

            conn_state = "available_unprobed"
            latency_ms: Optional[float] = None
            err_cat: Optional[str] = None
            api_ver: Optional[str] = prof.api_version or None

            if not enabled:
                conn_state = "disabled"
            elif rl_state == "rate_limited":
                conn_state = "temporarily_unavailable"
                err_cat = "rate_limit_or_circuit_open"
            elif req_auth and auth_state == "auth_required":
                # Do NOT call paid API or declare broken when credential merely isn't set!
                conn_state = "unprobed_auth_required"
            elif probe_live and prof.base_url:
                try:
                    validate_outbound_provider_url(prof.base_url, [prof.base_url.split("//", 1)[1].split("/", 1)[0]])
                    t0 = time.perf_counter()
                    if http_pinger is not None:
                        code, hdrs, _ = http_pinger(pid, prof.base_url)
                    else:
                        import httpx
                        with httpx.Client(timeout=3.0, follow_redirects=False) as cli:
                            resp = cli.head(prof.base_url)
                            code, hdrs = resp.status_code, dict(resp.headers)
                    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                    if code == 401 or code == 403:
                        auth_state = "auth_failed"
                        conn_state = "reachable_auth_failed"
                        err_cat = "http_auth_error"
                    elif code == 429:
                        rl_state = "rate_limited"
                        conn_state = "rate_limited"
                        err_cat = "http_429"
                    elif 200 <= code < 400:
                        conn_state = "reachable"
                        api_ver = hdrs.get("x-api-version", api_ver)
                    else:
                        conn_state = "unavailable"
                        err_cat = f"http_{code}"
                except ScopeBoundaryViolationError as exc:
                    conn_state = "blocked_ssrf"
                    err_cat = str(exc)
                except Exception as exc:
                    conn_state = "unavailable"
                    err_cat = type(exc).__name__

            records.append(
                ProviderHealthRecord(
                    session_id=session_id,
                    provider_id=pid,
                    display_name=prof.display_name,
                    category=prof.primary_category.value,
                    base_url=prof.base_url,
                    enabled=enabled,
                    connectivity_state=conn_state,
                    auth_state=auth_state,
                    rate_limit_state=rl_state,
                    quota_remaining=remaining,
                    latency_ms=latency_ms,
                    api_version=api_ver,
                    error_category=err_cat,
                    retry_eligible=(err_cat not in ("http_auth_error",)),
                )
            )
        return records
