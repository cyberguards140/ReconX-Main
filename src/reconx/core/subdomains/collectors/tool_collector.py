"""
ReconX Stage 10 — Universal Tool Subdomain Collector.
Executes registered external CLI tools (e.g. Subfinder, Assetfinder, Waybackurls)
through the Stage 6 universal execution framework with graceful missing-binary handling.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import shutil
from typing import Any

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.execution.models import ExecutionRequest
from reconx.core.execution.service import UniversalExecutionService
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.models import RawSubdomainFinding, SubdomainSourceType
from reconx.core.tools.registry import tool_registry

logger = logging.getLogger("reconx.core.subdomains.collectors.tool_collector")


class UniversalToolSubdomainCollector(BaseSubdomainCollector):
    """Executes external reconnaissance tools through the universal Stage 6 adapter engine."""

    def __init__(self, tool_id: str = "subfinder") -> None:
        self.tool_id = tool_id.lower().strip()
        tool_def = tool_registry.get_tool_definition(self.tool_id)
        name = tool_def.name if tool_def else f"Tool ({self.tool_id})"
        super().__init__(
            source_id=self.tool_id,
            source_name=name,
            source_type=SubdomainSourceType.PASSIVE_TOOL,
            reliability_weight=0.95 if self.tool_id == "subfinder" else 0.85,
        )

    async def collect(
        self,
        target: str,
        root_domain: str,
        timeout: float = 60.0,
        options: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        domain = root_domain or target
        adapter = tool_registry.get_adapter(self.tool_id)

        if not adapter:
            logger.debug(f"Adapter not registered for tool '{self.tool_id}'")
            return findings

        # Check binary availability
        binary_name = getattr(adapter.metadata, "binary", self.tool_id) if hasattr(adapter, "metadata") else self.tool_id
        is_installed = bool(shutil.which(binary_name))

        now = datetime.now(timezone.utc)
        opts = dict(options or {})

        try:
            # Execute through adapter
            res = await adapter.run(domain, options=opts, timeout=timeout)
            raw_stdout = res.stdout if hasattr(res, "stdout") else ""

            seen: set[str] = set()
            for line in raw_stdout.splitlines():
                candidate = line.strip().lower().rstrip(".")
                if not candidate or candidate.startswith("[") or candidate.startswith("*."):
                    continue
                # Ensure line looks like a valid hostname and belongs to target domain
                if not (candidate.endswith(f".{domain}") or candidate == domain):
                    continue

                norm = domain_normalizer.normalize(candidate)
                if norm.is_valid_syntax and norm.normalized_domain not in seen:
                    seen.add(norm.normalized_domain)
                    findings.append(
                        RawSubdomainFinding(
                            raw_domain=norm.normalized_domain,
                            source_id=self.source_id,
                            source_name=self.source_name,
                            source_type=self.source_type,
                            confidence_weight=self.reliability_weight,
                            discovered_at=now,
                            raw_evidence={
                                "tool": self.tool_id,
                                "duration_seconds": getattr(res, "duration_seconds", None),
                                "mode": getattr(res, "execution_mode", "standard"),
                            },
                        )
                    )

        except Exception as exc:
            logger.debug(f"Tool '{self.tool_id}' execution exception for {domain}: {exc}")

        return findings
