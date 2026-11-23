"""
ReconX Stage 23 — Network Tool Configuration & Unified Workflow REST API.
Provides endpoints for network tool inventory inspection, parameter parity catalogues,
boolean toggle audits, validation, dry-run serialization, profile management, and workflow planning.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.network_config.models import (
    NetworkConfigurationProfile,
    NetworkParameterDefinition,
    NetworkParameterValidationResult,
    NetworkProfileDomain,
    NetworkToolCategory,
    NetworkToolInventoryItem,
    NetworkWorkflowPlan,
)
from reconx.core.network_config.service import network_config_service

router = APIRouter(prefix="", tags=["network-config"])


class ValidateOptionsRequest(BaseModel):
    """Payload to validate options against a network tool's schema."""
    tool_id: str = Field(..., description="Target network tool ID (e.g. nmap, naabu, openssl)")
    options: Dict[str, Any] = Field(default_factory=dict, description="Dictionary of parameter options")
    target: Optional[str] = Field(None, description="Target hostname or IP address")
    allow_private: bool = Field(False, description="Authorize RFC 1918 / loopback targets")


class SerializeCommandRequest(BaseModel):
    """Payload to request safe command serialization (dry-run)."""
    tool_id: str = Field(..., description="Target network tool ID")
    options: Dict[str, Any] = Field(default_factory=dict, description="Dictionary of parameter options")
    target: Optional[str] = Field(None, description="Target hostname or IP address")
    executable_path: Optional[str] = Field(None, description="Executable binary path override")


class WorkflowPlanRequest(BaseModel):
    """Payload to request multi-stage network workflow compilation."""
    target: str = Field(..., description="Target domain, hostname, or IP address")
    profile_id: str = Field("combined_network_recon_pipeline", description="Configuration profile ID")
    override_options: Optional[Dict[str, Dict[str, Any]]] = Field(None, description="Per-tool option overrides")
    allow_private: bool = Field(False, description="Authorize RFC 1918 / loopback targets")


@router.get("/tools", response_model=List[NetworkToolInventoryItem])
async def list_tools_endpoint(
    category: Optional[str] = Query(None, description="Filter by category (PORT_DISCOVERY, SERVICE_DETECTION, etc.)"),
    installed_only: bool = Query(False, description="Filter installed and active tools only"),
) -> List[NetworkToolInventoryItem]:
    """Retrieve comprehensive inventory of all adopted and evaluated network reconnaissance tools."""
    cat_filter = None
    if category:
        try:
            cat_filter = NetworkToolCategory(category.strip().upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid category '{category}'. Valid: {[c.value for c in NetworkToolCategory]}",
            )
    return network_config_service.list_network_tools(category=cat_filter, installed_only=installed_only)


@router.get("/parameters/{tool_id}", response_model=List[NetworkParameterDefinition])
async def get_parameters_endpoint(
    tool_id: str,
    booleans_only: bool = Query(False, description="Filter boolean parameters only"),
) -> List[NetworkParameterDefinition]:
    """Retrieve authoritative parameter catalogue for a specific network tool."""
    params = network_config_service.get_tool_parameters(tool_id)
    if not params:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found or has no catalogued parameters.",
        )
    if booleans_only:
        params = [p for p in params if p.param_type == "boolean"]
    return params


@router.get("/audit")
async def get_audit_endpoint() -> Dict[str, Any]:
    """Retrieve parameter parity audit and boolean ON/OFF toggle classification across network tools."""
    return network_config_service.audit_parameter_parity()


@router.post("/validate", response_model=NetworkParameterValidationResult)
async def validate_options_endpoint(
    payload: ValidateOptionsRequest,
) -> NetworkParameterValidationResult:
    """Validate parameter options against network tool constraints, boundaries, and dependencies."""
    return network_config_service.validate_options(
        tool_id=payload.tool_id,
        options=payload.options,
        target=payload.target,
        allow_private=payload.allow_private,
    )


@router.post("/serialize")
async def serialize_command_endpoint(
    payload: SerializeCommandRequest,
) -> Dict[str, Any]:
    """Construct safe, array-based command tokens and dry-run preview."""
    tokens, preview = network_config_service.build_command(
        tool_id=payload.tool_id,
        options=payload.options,
        target=payload.target,
        executable_path=payload.executable_path,
    )
    return {
        "tool_id": payload.tool_id,
        "target": payload.target,
        "tokens": tokens,
        "safe_preview": preview,
    }


@router.get("/profiles", response_model=List[NetworkConfigurationProfile])
async def list_profiles_endpoint(
    domain: Optional[str] = Query(None, description="Filter by domain (PORT_DISCOVERY, TCP_DISCOVERY, etc.)"),
) -> List[NetworkConfigurationProfile]:
    """List network configuration profiles across the 10 functional domains."""
    d_filter = None
    if domain:
        try:
            d_filter = NetworkProfileDomain(domain.strip().upper())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid profile domain '{domain}'. Valid: {[d.value for d in NetworkProfileDomain]}",
            )
    return network_config_service.list_profiles(domain=d_filter)


@router.get("/profiles/{profile_id}", response_model=NetworkConfigurationProfile)
async def get_profile_endpoint(
    profile_id: str,
) -> NetworkConfigurationProfile:
    """Retrieve comprehensive details of a configuration profile."""
    prof = network_config_service.get_profile(profile_id)
    if not prof:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration profile '{profile_id}' not found.",
        )
    return prof


@router.post("/profiles", response_model=NetworkConfigurationProfile)
async def save_profile_endpoint(
    profile: NetworkConfigurationProfile,
) -> NetworkConfigurationProfile:
    """Create or update a custom network configuration profile."""
    return network_config_service.save_custom_profile(profile)


@router.delete("/profiles/{profile_id}")
async def delete_profile_endpoint(
    profile_id: str,
) -> Dict[str, Any]:
    """Delete a custom configuration profile (built-in profiles cannot be deleted)."""
    success = network_config_service.delete_custom_profile(profile_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Profile '{profile_id}' cannot be deleted (either not found or is a built-in profile).",
        )
    return {"status": "deleted", "profile_id": profile_id}


@router.post("/plan", response_model=NetworkWorkflowPlan)
async def plan_workflow_endpoint(
    payload: WorkflowPlanRequest,
) -> NetworkWorkflowPlan:
    """Compile multi-stage network workflow plan with dry-run commands and budget limits."""
    try:
        return network_config_service.plan_workflow(
            target=payload.target,
            profile_id=payload.profile_id,
            override_options=payload.override_options,
            allow_private=payload.allow_private,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
