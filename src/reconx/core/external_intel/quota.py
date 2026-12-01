"""
ReconX Stage 40 — Provider Rate-Limit, Quota & Circuit-Breaker Coordinator.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta, timezone
import time
from typing import Deque, Dict, Mapping, Optional, Tuple

from reconx.core.external_intel.models import CircuitState, QuotaSourceType, QuotaStatus


class QuotaRateLimitManager:
    """Enforces per-provider RPM windows, daily/monthly budgets, Retry-After & circuit breakers."""

    def __init__(self) -> None:
        self._quotas: Dict[str, QuotaStatus] = {}
        self._rpm_timestamps: Dict[str, Deque[float]] = {}

    def ensure_provider(
        self,
        provider_id: str,
        *,
        rpm_limit: Optional[int] = None,
        daily_limit: Optional[int] = None,
        monthly_limit: Optional[int] = None,
    ) -> QuotaStatus:
        q = self._quotas.get(provider_id)
        if q is None:
            q = QuotaStatus(
                provider_id=provider_id,
                quota_source=(
                    QuotaSourceType.LOCALLY_ESTIMATED
                    if (daily_limit or monthly_limit or rpm_limit)
                    else QuotaSourceType.UNKNOWN
                ),
                daily_limit=daily_limit,
                monthly_limit=monthly_limit,
                rpm_limit=rpm_limit,
            )
            self._quotas[provider_id] = q
        else:
            if rpm_limit is not None:
                q.rpm_limit = rpm_limit
            if daily_limit is not None:
                q.daily_limit = daily_limit
            if monthly_limit is not None:
                q.monthly_limit = monthly_limit
        return q

    def get_status(self, provider_id: str) -> Optional[QuotaStatus]:
        return self._quotas.get(provider_id)

    def set_manual_pause(self, provider_id: str, paused: bool) -> QuotaStatus:
        q = self.ensure_provider(provider_id)
        q.manual_paused = paused
        q.updated_at = datetime.now(timezone.utc)
        return q

    def can_execute(
        self,
        provider_id: str,
        *,
        cost: int = 1,
        respect_limits: bool = True,
        warning_pct: int = 80,
    ) -> Tuple[bool, Optional[str]]:
        q = self.ensure_provider(provider_id)
        now_dt = datetime.now(timezone.utc)
        now_ts = time.time()

        if q.manual_paused:
            return False, "Provider manually paused."

        if q.circuit_state == CircuitState.OPEN:
            if q.cooldown_until and now_dt < q.cooldown_until:
                return False, f"Circuit breaker open until {q.cooldown_until.isoformat()}."
            q.circuit_state = CircuitState.HALF_OPEN

        if respect_limits and q.cooldown_until and now_dt < q.cooldown_until:
            return False, f"Provider rate-limit cooldown active until {q.cooldown_until.isoformat()}."

        if respect_limits:
            if q.remaining_reported is not None and q.remaining_reported < cost:
                q.exhausted = True
                return False, "Provider-reported quota exhausted (remaining=0)."
            if q.daily_limit is not None and q.requests_made_day + cost > q.daily_limit:
                q.exhausted = True
                return False, f"Daily local quota budget reached ({q.requests_made_day}/{q.daily_limit})."
            if q.monthly_limit is not None and q.requests_made_month + cost > q.monthly_limit:
                q.exhausted = True
                return False, f"Monthly local quota budget reached ({q.requests_made_month}/{q.monthly_limit})."
            if q.rpm_limit:
                win = self._rpm_timestamps.setdefault(provider_id, deque())
                while win and now_ts - win[0] >= 60.0:
                    win.popleft()
                if len(win) + cost > q.rpm_limit:
                    return False, f"Provider per-minute rate limit ({q.rpm_limit} rpm) reached."

        # Update warning flags cleanly
        q.usage_warning_pct = warning_pct
        if q.daily_limit and (q.requests_made_day / max(1, q.daily_limit)) * 100 >= warning_pct:
            q.near_limit = True
        elif q.monthly_limit and (q.requests_made_month / max(1, q.monthly_limit)) * 100 >= warning_pct:
            q.near_limit = True
        return True, None

    def record_request_attempt(self, provider_id: str, *, cost: int = 1) -> None:
        q = self.ensure_provider(provider_id)
        now_dt = datetime.now(timezone.utc)
        q.requests_made_total += cost
        q.requests_made_day += cost
        q.requests_made_month += cost
        q.updated_at = now_dt
        win = self._rpm_timestamps.setdefault(provider_id, deque())
        for _ in range(max(1, cost)):
            win.append(time.time())

    def record_success(self, provider_id: str, headers: Optional[Mapping[str, str]] = None) -> QuotaStatus:
        q = self.ensure_provider(provider_id)
        q.circuit_state = CircuitState.CLOSED
        q.failure_streak = 0
        q.cooldown_until = None
        if headers:
            self._ingest_headers(q, headers)
        q.updated_at = datetime.now(timezone.utc)
        return q

    def record_failure(
        self,
        provider_id: str,
        *,
        status_code: Optional[int] = None,
        headers: Optional[Mapping[str, str]] = None,
        cooldown_seconds: int = 60,
        enable_circuit_breaker: bool = True,
    ) -> QuotaStatus:
        q = self.ensure_provider(provider_id)
        now_dt = datetime.now(timezone.utc)
        if headers:
            self._ingest_headers(q, headers)

        if status_code == 429:
            retry_s = q.retry_after_seconds or cooldown_seconds
            q.cooldown_until = now_dt + timedelta(seconds=max(5, retry_s))
        elif status_code in (401, 403):
            # Auth errors do not trip server failure retries, mark failure streak cleanly
            q.failure_streak += 1
        else:
            q.failure_streak += 1
            if enable_circuit_breaker and q.failure_streak >= 3:
                q.circuit_state = CircuitState.OPEN
                q.cooldown_until = now_dt + timedelta(seconds=max(10, cooldown_seconds))

        q.updated_at = now_dt
        return q

    @staticmethod
    def _ingest_headers(q: QuotaStatus, headers: Mapping[str, str]) -> None:
        lower_h = {str(k).lower(): str(v).strip() for k, v in headers.items()}
        for rk in ("x-ratelimit-remaining", "x-rate-limit-remaining", "ratelimit-remaining"):
            if rk in lower_h and lower_h[rk].isdigit():
                q.remaining_reported = int(lower_h[rk])
                q.quota_source = QuotaSourceType.PROVIDER_REPORTED
                if q.remaining_reported <= 0:
                    q.exhausted = True
                break
        if "retry-after" in lower_h and lower_h["retry-after"].isdigit():
            q.retry_after_seconds = int(lower_h["retry-after"])
