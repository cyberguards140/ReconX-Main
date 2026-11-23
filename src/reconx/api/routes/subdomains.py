"""
ReconX Stage 10 — Subdomain Enumeration REST API Routes.
Exposes endpoints for multi-source subdomain discovery, source health/capabilities,
DNS validation, and execution statistics.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.subdomains.coordinator import subdomain_coordinator
from reconx.core.subdomains.models import (
    DiscoveredSubdomainRecord,
    EnumerationPlan,
    EnumerationStatistics,
    SubdomainEnumerationResult,
    SubdomainSourceProfile,
)
from reconx.core.subdomains.source_registry import subdomain_source_registry

router = APIRouter(prefix="", tags=["subdomains"])


class EnumerateSubdomainsRequest(BaseModel):
    target: str = Field(..., description="Target domain to discover subdomains for")
    enabled_sources: Optional[list[str]] = Field(None, description="Specific sources to enable")
    run_passive: bool = Field(True, description="Enable passive OSINT sources")
    run_active: bool = Field(False, description="Enable active candidate DNS probing")
    active_wordlist: Optional[str] = Field(None, description="Custom wordlist file path")
    active_limit: int = Field(50, description="Active candidate query limit", ge=1, le=500)
    validate_dns: bool = Field(True, description="Perform live DNS resolution")
    filter_wildcards: bool = Field(True, description="Filter wildcard responses from primary output")
    persist_results: bool = Field(False, description="Persist discovered assets to Stage 7 intelligence database")
    project_id: str = Field("default", description="Project workspace identifier")


@router.get("/sources", response_model=list[SubdomainSourceProfile])
async def list_subdomain_sources() -> list[SubdomainSourceProfile]:
    """Retrieve catalog of all supported passive, active, CT, and tool discovery sources."""
    return subdomain_source_registry.list_sources()


@router.post("/enumerate", response_model=SubdomainEnumerationResult)
async def enumerate_subdomains(req: EnumerateSubdomainsRequest) -> SubdomainEnumerationResult:
    """Execute multi-source subdomain enumeration."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )

    plan = EnumerationPlan(
        target=req.target.strip(),
        project_id=req.project_id,
        enabled_sources=req.enabled_sources or [],
        run_passive=req.run_passive,
        run_active=req.run_active,
        active_wordlist=req.active_wordlist,
        active_limit=req.active_limit,
        validate_dns=req.validate_dns,
        filter_wildcards=req.filter_wildcards,
        persist_results=req.persist_results,
    )

    try:
        return await subdomain_coordinator.enumerate(plan)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Enumeration failed: {str(exc)}",
        )


@router.get("/{target}", response_model=list[DiscoveredSubdomainRecord])
async def get_target_subdomains(
    target: str,
    validate_dns: bool = Query(True, description="Perform live DNS resolution"),
    project_id: str = Query("default", description="Project workspace identifier"),
) -> list[DiscoveredSubdomainRecord]:
    """Retrieve discovered subdomains for a target domain."""
    if not target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target cannot be empty",
        )

    plan = EnumerationPlan(
        target=target.strip(),
        project_id=project_id,
        run_passive=True,
        run_active=False,
        validate_dns=validate_dns,
    )

    res = await subdomain_coordinator.enumerate(plan)
    return res.subdomains


@router.get("/{target}/stats", response_model=EnumerationStatistics)
async def get_target_stats(
    target: str,
    project_id: str = Query("default", description="Project workspace identifier"),
) -> EnumerationStatistics:
    """Retrieve operational statistics and source telemetry for target enumeration."""
    if not target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target cannot be empty",
        )

    plan = EnumerationPlan(
        target=target.strip(),
        project_id=project_id,
        run_passive=True,
        run_active=False,
        validate_dns=False,
    )

    res = await subdomain_coordinator.enumerate(plan)
    return res.stats
