"""ReconX Stage 29 — Virtual Host Discovery API Routes.

Provides RESTful endpoints for operational profile retrieval, virtual host discovery
orchestration, session tracking, observation querying, relationship mapping, and exports.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.vhost.models import (
    VirtualHostDiscoveryConfig,
    VirtualHostDiscoveryMode,
    VirtualHostDiscoverySession,
    VirtualHostObservation,
    VirtualHostRelationship,
)
from reconx.core.vhost.service import virtual_host_service

router = APIRouter()


class DiscoverRequest(BaseModel):
    """Payload to initiate a virtual host discovery session."""
    target: str
    target_ip: Optional[str] = None
    target_host: Optional[str] = None
    profile: Optional[str] = None
    discovery_mode: Optional[VirtualHostDiscoveryMode] = None
    candidates: Optional[List[str]] = None
    ports: Optional[List[int]] = None
    schemes: Optional[List[str]] = None
    concurrency: Optional[int] = None
    rate_limit: Optional[int] = None
    timeout_seconds: Optional[float] = None
    allow_private_ips: bool = False
    follow_redirects: bool = False
    verify_ssl: bool = False


@router.get("/profiles", response_model=Dict[str, Any])
async def get_profiles():
    """Retrieve operational virtual host discovery profiles."""
    return virtual_host_service.get_profiles()


@router.post("/discover")
async def start_discovery(req: DiscoverRequest):
    """Initiate a virtual host discovery session against a target endpoint."""
    target_ip = req.target_ip or req.target
    target_host = req.target_host or req.target

    config = VirtualHostDiscoveryConfig(
        target_ip=target_ip,
        target_host=target_host,
        allow_private_ips=req.allow_private_ips,
        follow_redirects=req.follow_redirects,
        verify_ssl=req.verify_ssl,
    )

    if req.profile and req.profile in virtual_host_service.PROFILES:
        prof = virtual_host_service.PROFILES[req.profile]
        config.discovery_mode = prof.get("discovery_mode", VirtualHostDiscoveryMode.HYBRID)
        config.concurrency = prof.get("concurrency", 5)
        config.rate_limit = prof.get("rate_limit", 10)
        config.timeout_seconds = prof.get("timeout_seconds", 10.0)
        config.ports = prof.get("ports", [80, 443])
        config.schemes = prof.get("schemes", ["http", "https"])

    if req.discovery_mode:
        config.discovery_mode = req.discovery_mode
    if req.candidates:
        config.candidates = req.candidates
    if req.ports:
        config.ports = req.ports
    if req.schemes:
        config.schemes = req.schemes
    if req.concurrency:
        config.concurrency = req.concurrency
    if req.rate_limit is not None:
        config.rate_limit = req.rate_limit
    if req.timeout_seconds:
        config.timeout_seconds = req.timeout_seconds

    try:
        session, observations, relationships = await virtual_host_service.run_discovery(
            config=config, explicit_candidates=req.candidates
        )
    except Exception as err:
        raise HTTPException(status_code=500, detail=f"Discovery failed: {str(err)}")

    return {
        "session": session.model_dump(),
        "total_observations": len(observations),
        "total_relationships": len(relationships),
        "distinct_vhosts": session.distinct_vhosts_count,
    }


@router.get("/sessions", response_model=List[VirtualHostDiscoverySession])
async def list_sessions():
    """List all tracked virtual host discovery sessions."""
    return virtual_host_service.list_sessions()


@router.get("/sessions/{session_id}", response_model=VirtualHostDiscoverySession)
async def get_session(session_id: str):
    """Retrieve details and status for a specific discovery session."""
    session = virtual_host_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return session


@router.get("/sessions/{session_id}/observations", response_model=List[VirtualHostObservation])
async def get_observations(
    session_id: str,
    distinct_only: bool = Query(False, description="Filter for only distinct virtual hosts"),
):
    """Retrieve virtual host observations recorded for a session."""
    session = virtual_host_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    obs = virtual_host_service.get_observations(session_id)
    if distinct_only:
        return [o for o in obs if o.is_distinct_vhost]
    return obs


@router.get("/sessions/{session_id}/relationships", response_model=List[VirtualHostRelationship])
async def get_relationships(session_id: str):
    """Retrieve entity relationships mapped for a session."""
    session = virtual_host_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return virtual_host_service.get_relationships(session_id)


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    format: str = Query("json", description="Export format: json, jsonl, csv, markdown, html"),
):
    """Export virtual host discovery results in specified format."""
    session = virtual_host_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    fmt = format.lower()
    if fmt == "json":
        data = virtual_host_service.export_json(session_id)
        return Response(content=data, media_type="application/json")
    elif fmt == "jsonl":
        data = virtual_host_service.export_jsonl(session_id)
        return Response(content=data, media_type="application/x-ndjson")
    elif fmt == "csv":
        data = virtual_host_service.export_csv(session_id)
        return Response(content=data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=vhost_{session_id}.csv"})
    elif fmt == "html":
        data = virtual_host_service.export_html(session_id)
        return Response(content=data, media_type="text/html")
    else:
        data = virtual_host_service.export_markdown(session_id)
        return Response(content=data, media_type="text/markdown")
