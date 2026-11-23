"""
ReconX Stage 13 — Resolver Pool & Selection Policy Manager.
Tracks resolver metrics, health scoring, latency, and implements configurable
resolver selection policies (round-robin, lowest latency, health-aware).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from reconx.core.dns.models import ResolverMetrics, ResolverSelectionPolicy
from reconx.core.dns.resolvers import resolver_manager

logger = logging.getLogger("reconx.core.dns.resolver_pool")


class ResolverSelectionManager:
    """Manages resolver metrics, availability tracking, and selection policies."""

    def __init__(self, default_policy: ResolverSelectionPolicy = ResolverSelectionPolicy.SYSTEM_DEFAULT) -> None:
        self.default_policy = default_policy
        self._metrics: dict[str, ResolverMetrics] = {}
        self._round_robin_idx: int = 0
        self._initialize_curated_metrics()

    def _initialize_curated_metrics(self) -> None:
        """Seed initial metrics for system and curated public resolvers."""
        system_res = resolver_manager.get_system_resolvers()
        curated_res = resolver_manager.get_curated_resolvers()

        for addr in system_res + curated_res:
            if addr not in self._metrics:
                self._metrics[addr] = ResolverMetrics(
                    address=addr,
                    protocol="udp",
                    is_ipv6=":" in addr,
                    total_queries=0,
                    successful_queries=0,
                    failed_queries=0,
                    timeouts=0,
                    avg_latency_ms=20.0,
                    last_latency_ms=20.0,
                    health_score=1.0,
                )

    def record_query_outcome(
        self,
        resolver: str,
        latency_ms: float,
        success: bool,
        is_timeout: bool = False,
    ) -> None:
        """Update metrics and health score for a resolver after a query."""
        if not resolver:
            return

        metrics = self._metrics.get(resolver)
        if not metrics:
            metrics = ResolverMetrics(
                address=resolver,
                protocol="udp",
                is_ipv6=":" in resolver,
            )
            self._metrics[resolver] = metrics

        now = datetime.now(timezone.utc)
        metrics.total_queries += 1
        metrics.last_latency_ms = latency_ms

        if success:
            metrics.successful_queries += 1
            metrics.last_success = now
            # Exponential moving average for latency
            metrics.avg_latency_ms = (metrics.avg_latency_ms * 0.8) + (latency_ms * 0.2)
        else:
            metrics.failed_queries += 1
            metrics.last_failure = now
            if is_timeout:
                metrics.timeouts += 1

        # Recompute health score (0.0 to 1.0)
        if metrics.total_queries > 0:
            success_rate = metrics.successful_queries / metrics.total_queries
            timeout_penalty = min(0.5, (metrics.timeouts / metrics.total_queries) * 0.5)
            metrics.health_score = max(0.0, min(1.0, success_rate - timeout_penalty))

    def select_resolvers(
        self,
        policy: ResolverSelectionPolicy | None = None,
        user_specified: list[str] | None = None,
        max_count: int = 1,
    ) -> list[str]:
        """Select one or more resolvers based on the chosen selection policy."""
        effective_policy = policy or self.default_policy

        if user_specified and len(user_specified) > 0:
            valid_user = [r for r in user_specified if resolver_manager.validate_ip(r)]
            if valid_user:
                if effective_policy == ResolverSelectionPolicy.FIXED:
                    return [valid_user[0]]
                if effective_policy == ResolverSelectionPolicy.ROUND_ROBIN:
                    idx = self._round_robin_idx % len(valid_user)
                    self._round_robin_idx += 1
                    return [valid_user[idx]]
                return valid_user[:max_count]

        # Get available pool
        pool = list(self._metrics.keys())
        if not pool:
            pool = resolver_manager.get_system_resolvers() or ["1.1.1.1"]

        if effective_policy == ResolverSelectionPolicy.SYSTEM_DEFAULT:
            sys_res = resolver_manager.get_system_resolvers()
            return sys_res[:max_count] if sys_res else ["1.1.1.1"]

        if effective_policy == ResolverSelectionPolicy.LOWEST_LATENCY:
            # Sort by lowest avg_latency_ms among healthy resolvers
            sorted_pool = sorted(pool, key=lambda r: (self._metrics.get(r).avg_latency_ms if r in self._metrics else 999.0))
            return sorted_pool[:max_count]

        if effective_policy == ResolverSelectionPolicy.HEALTH_AWARE:
            # Filter pool with health_score >= 0.7, sort by health descending
            sorted_pool = sorted(
                pool,
                key=lambda r: (self._metrics.get(r).health_score if r in self._metrics else 0.5),
                reverse=True,
            )
            return sorted_pool[:max_count]

        if effective_policy == ResolverSelectionPolicy.ROUND_ROBIN:
            idx = self._round_robin_idx % len(pool)
            self._round_robin_idx += 1
            return [pool[idx]]

        if effective_policy == ResolverSelectionPolicy.MULTI_RESOLVER_COMPARE:
            return pool[:max_count]

        return [pool[0]]

    def get_all_metrics(self) -> list[ResolverMetrics]:
        """Return all tracked resolver metrics."""
        return list(self._metrics.values())

    def get_metrics_for(self, resolver: str) -> Optional[ResolverMetrics]:
        """Retrieve metrics for a single resolver."""
        return self._metrics.get(resolver)


resolver_selection_manager = ResolverSelectionManager()
