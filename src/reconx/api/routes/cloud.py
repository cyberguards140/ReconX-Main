"""
ReconX Stage 15 — Cloud & Infrastructure REST API Endpoints.
Exposes endpoints for cloud provider directories, official IP range dataset lifecycle,
DNS/CNAME pattern identification, multi-role infrastructure classification, and drift tracking.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudDatasetMetadata,
    CloudProviderCategory,
    CloudProviderDefinition,
    CloudQueryConfig,
)
from reconx.core.cloud.service import cloud_service

router = APIRouter(prefix="", tags=["cloud"])


class CloudClassifyAPIRequest(BaseModel):
    """Payload for cloud infrastructure classification."""
    target: str = Field(..., description="Target domain or IP address")
    ips: Optional[list[str]] = Field(None, description="Known resolved IP addresses")
    cnames: Optional[list[str]] = Field(None, description="Known CNAME target hostnames")
    ns_records: Optional[list[str]] = Field(None, description="Authoritative nameservers")
    asns: Optional[list[int]] = Field(None, description="Associated Autonomous System Numbers")
    http_headers: Optional[dict[str, str]] = Field(None, description="Observed HTTP response headers")
    enable_datasets: bool = Field(True, description="Enable official cloud IP range matching")
    enable_patterns: bool = True
    project_id: Optional[str] = Field(None, description="Active project ID for Stage 7 persistence")
    scan_id: Optional[str] = None


class DatasetUpdateAPIRequest(BaseModel):
    """Payload for triggering official cloud dataset updates."""
    custom_url: Optional[str] = Field(None, description="Optional custom published range URL")


@router.get("/providers", response_model=list[CloudProviderDefinition])
async def list_providers_endpoint(
    category: Optional[str] = Query(None, description="Filter by category (cloud, hosting, cdn, app)"),
) -> list[CloudProviderDefinition]:
    """List recognized cloud, hosting, CDN, and application platform providers."""
    cat_filter = None
    if category:
        c_upper = category.upper()
        if "CLOUD" in c_upper:
            cat_filter = CloudProviderCategory.CLOUD_INFRASTRUCTURE
        elif "HOST" in c_upper:
            cat_filter = CloudProviderCategory.HOSTING_PLATFORM
        elif "CDN" in c_upper or "EDGE" in c_upper:
            cat_filter = CloudProviderCategory.CDN_EDGE
        elif "APP" in c_upper:
            cat_filter = CloudProviderCategory.APPLICATION_PLATFORM

    return cloud_service.list_providers(category=cat_filter)


@router.get("/providers/{provider_id}", response_model=CloudProviderDefinition)
async def get_provider_endpoint(provider_id: str) -> CloudProviderDefinition:
    """Retrieve detailed metadata for a specific cloud or hosting provider."""
    p = cloud_service.get_provider(provider_id)
    if not p:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cloud provider '{provider_id}' not found in registry",
        )
    return p


@router.get("/classify/{target:path}", response_model=CloudAssetClassification)
async def classify_target_get_endpoint(
    target: str,
    ips: Optional[str] = Query(None, description="Comma-separated IP addresses"),
    cnames: Optional[str] = Query(None, description="Comma-separated CNAME targets"),
    asns: Optional[str] = Query(None, description="Comma-separated ASNs"),
    no_datasets: bool = Query(False, description="Skip official IP dataset matching"),
    no_patterns: bool = Query(False, description="Skip CNAME pattern matching"),
    project_id: Optional[str] = Query(None, description="Optional project ID"),
) -> CloudAssetClassification:
    """Classify cloud infrastructure, CDN fronting, and services for a target asset."""
    clean = (target or "").strip()
    if not clean:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target cannot be empty")

    ip_list = [x.strip() for x in ips.split(",") if x.strip()] if ips else None
    cname_list = [x.strip() for x in cnames.split(",") if x.strip()] if cnames else None
    asn_list = [int(x.strip()) for x in asns.split(",") if x.strip().isdigit()] if asns else None

    cfg = CloudQueryConfig(
        enable_datasets=not no_datasets,
        enable_patterns=not no_patterns,
        project_id=project_id,
    )

    return await cloud_service.classify_target(
        target=clean,
        config=cfg,
        ips=ip_list,
        cnames=cname_list,
        asns=asn_list,
    )


@router.post("/classify", response_model=CloudAssetClassification)
async def classify_target_post_endpoint(req: CloudClassifyAPIRequest) -> CloudAssetClassification:
    """Execute multi-vector cloud classification via JSON payload."""
    clean = (req.target or "").strip()
    if not clean:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target cannot be empty")

    cfg = CloudQueryConfig(
        enable_datasets=req.enable_datasets,
        enable_patterns=req.enable_patterns,
        project_id=req.project_id,
        scan_id=req.scan_id,
    )

    return await cloud_service.classify_target(
        target=clean,
        config=cfg,
        ips=req.ips,
        cnames=req.cnames,
        ns_records=req.ns_records,
        asns=req.asns,
        http_headers=req.http_headers,
    )


@router.get("/datasets", response_model=list[CloudDatasetMetadata])
async def list_datasets_endpoint() -> list[CloudDatasetMetadata]:
    """List loaded official cloud provider IP range datasets."""
    return cloud_service.list_datasets()


@router.get("/datasets/{provider_id}", response_model=CloudDatasetMetadata)
async def get_dataset_status_endpoint(provider_id: str) -> CloudDatasetMetadata:
    """Retrieve status and metadata for a provider IP range dataset."""
    meta = cloud_service.get_dataset_status(provider_id)
    if not meta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No dataset found for provider '{provider_id}'",
        )
    return meta


@router.post("/datasets/{provider_id}/update", response_model=CloudDatasetMetadata)
async def update_dataset_endpoint(
    provider_id: str,
    req: Optional[DatasetUpdateAPIRequest] = None,
) -> CloudDatasetMetadata:
    """Fetch, validate, and update IP prefix ranges for a cloud provider."""
    custom_url = req.custom_url if req else None
    try:
        return await cloud_service.update_dataset(provider_id, custom_url=custom_url)
    except SecurityError as se:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(se))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Update failed: {e}")


@router.get("/datasets/{provider_id}/compare")
async def compare_dataset_endpoint(provider_id: str) -> dict[str, Any]:
    """Compare active dataset against previous version for prefix additions or removals."""
    return cloud_service.compare_datasets(provider_id)


@router.get("/history/{target:path}")
async def get_target_history_endpoint(target: str) -> list[dict[str, Any]]:
    """Retrieve historical infrastructure and hosting drift timeline for an asset."""
    clean = (target or "").strip()
    return cloud_service.get_target_history(clean)
