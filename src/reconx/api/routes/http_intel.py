"""
ReconX Stage 24 — HTTP Intelligence & Web Technology Discovery REST API Endpoints.
Provides authenticated, validated operations for HTTP probing, header analysis, cookie inspection,
redirect chain tracking, technology fingerprinting, response comparison, and export.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.core.http.models import (
    CookieMetadata,
    HttpHeaderObservation,
    HttpMethod,
    HttpRequestConfig,
    HttpResponseComparison,
    HttpResponseObservation,
    RedirectChain,
    TechnologyObservation,
)
from reconx.core.http.service import http_intelligence_service

router = APIRouter(prefix="", tags=["http-intelligence"])


class ProbeRequest(BaseModel):
    """Payload to request an authorized HTTP probe."""
    target: str = Field(..., description="Target URL, hostname, or IP address")
    method: HttpMethod = Field(HttpMethod.GET, description="HTTP method (GET or HEAD)")
    user_agent: Optional[str] = Field(None, description="Custom User-Agent")
    custom_headers: Dict[str, str] = Field(default_factory=dict, description="Custom headers dictionary")
    timeout: float = Field(15.0, description="Total timeout in seconds")
    follow_redirects: bool = Field(True, description="Whether to trace HTTP redirect chains")
    max_redirects: int = Field(5, description="Maximum redirect hops to follow")
    verify_tls: bool = Field(True, description="Verify TLS certificates")
    allow_private: bool = Field(False, description="Authorize RFC 1918 / loopback targets")
    sample_body: bool = Field(True, description="Extract HTML title and metadata")


class BatchProbeRequest(BaseModel):
    """Payload to request multiple HTTP probes."""
    targets: List[str] = Field(..., description="List of target URLs or hostnames")
    method: HttpMethod = Field(HttpMethod.GET, description="HTTP method")
    timeout: float = Field(10.0, description="Per-probe timeout in seconds")
    allow_private: bool = Field(False, description="Authorize RFC 1918 / loopback targets")


class CompareRequest(BaseModel):
    """Payload to request differential comparison between two target responses."""
    target_a: str = Field(..., description="First target URL")
    target_b: str = Field(..., description="Second target URL")
    allow_private: bool = Field(False, description="Authorize RFC 1918 targets if applicable")


@router.post("/probe", response_model=HttpResponseObservation)
async def probe_endpoint(payload: ProbeRequest) -> HttpResponseObservation:
    """Execute a controlled, safe HTTP GET/HEAD probe against an authorized web target."""
    cfg = HttpRequestConfig(
        method=payload.method,
        total_timeout=payload.timeout,
        read_timeout=payload.timeout,
        follow_redirects=payload.follow_redirects,
        max_redirects=payload.max_redirects,
        verify_tls=payload.verify_tls,
        allow_private=payload.allow_private,
        sample_body=payload.sample_body,
        custom_headers=payload.custom_headers,
    )
    if payload.user_agent:
        cfg.user_agent = payload.user_agent

    obs = http_intelligence_service.inspect_url(payload.target, config=cfg)
    return obs


@router.post("/batch", response_model=List[HttpResponseObservation])
async def batch_probe_endpoint(payload: BatchProbeRequest) -> List[HttpResponseObservation]:
    """Execute batch HTTP inspection over an inventory of target URLs."""
    cfg = HttpRequestConfig(
        method=payload.method,
        total_timeout=payload.timeout,
        read_timeout=payload.timeout,
        allow_private=payload.allow_private,
    )
    return http_intelligence_service.inspect_targets(payload.targets, config=cfg)


@router.get("/headers", response_model=List[HttpHeaderObservation])
async def headers_endpoint(
    target: str = Query(..., description="Target URL or hostname"),
    allow_private: bool = Query(False, description="Authorize private targets"),
) -> List[HttpHeaderObservation]:
    """Inspect and analyze HTTP response headers and security posture."""
    cfg = HttpRequestConfig(allow_private=allow_private)
    obs = http_intelligence_service.inspect_url(target, config=cfg)
    if obs.is_error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=obs.error_message or "Failed to retrieve headers from target",
        )
    return obs.header_observations


@router.get("/cookies", response_model=List[CookieMetadata])
async def cookies_endpoint(
    target: str = Query(..., description="Target URL or hostname"),
    allow_private: bool = Query(False, description="Authorize private targets"),
) -> List[CookieMetadata]:
    """Inspect Set-Cookie attributes with sensitive values safely redacted."""
    cfg = HttpRequestConfig(allow_private=allow_private)
    obs = http_intelligence_service.inspect_url(target, config=cfg)
    if obs.is_error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=obs.error_message or "Failed to retrieve cookies from target",
        )
    return obs.cookies


@router.get("/redirects", response_model=RedirectChain)
async def redirects_endpoint(
    target: str = Query(..., description="Target URL or hostname"),
    allow_private: bool = Query(False, description="Authorize private targets"),
) -> RedirectChain:
    """Trace and validate HTTP redirect hops and scheme transitions."""
    cfg = HttpRequestConfig(allow_private=allow_private, follow_redirects=True)
    obs = http_intelligence_service.inspect_url(target, config=cfg)
    return obs.redirect_chain


@router.get("/technologies", response_model=List[TechnologyObservation])
async def technologies_endpoint(
    target: str = Query(..., description="Target URL or hostname"),
    allow_private: bool = Query(False, description="Authorize private targets"),
) -> List[TechnologyObservation]:
    """Discover web servers, reverse proxies, frameworks, and CMS components."""
    cfg = HttpRequestConfig(allow_private=allow_private)
    obs = http_intelligence_service.inspect_url(target, config=cfg)
    return obs.technologies


@router.post("/compare", response_model=HttpResponseComparison)
async def compare_endpoint(payload: CompareRequest) -> HttpResponseComparison:
    """Compare two HTTP responses across hosts, schemes, or ports."""
    cfg = HttpRequestConfig(allow_private=payload.allow_private)
    obs_a = http_intelligence_service.inspect_url(payload.target_a, config=cfg)
    obs_b = http_intelligence_service.inspect_url(payload.target_b, config=cfg)
    return http_intelligence_service.compare_observations(obs_a, obs_b)


@router.get("/export")
async def export_endpoint(
    target: str = Query(..., description="Target URL or hostname"),
    format_type: str = Query("json", description="Export format: json, jsonl, csv, markdown"),
    allow_private: bool = Query(False, description="Authorize private targets"),
) -> Response:
    """Export HTTP intelligence observation into formatted dossier."""
    cfg = HttpRequestConfig(allow_private=allow_private)
    obs = http_intelligence_service.inspect_url(target, config=cfg)
    try:
        exported = http_intelligence_service.export_observations([obs], format_type=format_type)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    media_type = "application/json"
    if format_type.lower() == "csv":
        media_type = "text/csv"
    elif format_type.lower() in ("md", "markdown"):
        media_type = "text/markdown"
    elif format_type.lower() == "jsonl":
        media_type = "application/x-ndjson"

    return Response(content=exported, media_type=media_type)
