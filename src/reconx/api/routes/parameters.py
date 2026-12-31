"""
Universal Tool Parameter REST API Routes for ReconX V3.0.0.
Stage 5: Parameter schemas, validation, argument construction, presets, and coverage reporting.
"""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.parameters.builder import BuiltCommand, ParameterValidationError
from reconx.core.parameters.definitions import ToolParameterSchema
from reconx.core.parameters.registry import parameter_registry
from reconx.core.parameters.validator import ValidationResult

router = APIRouter(prefix="/parameters", tags=["Parameters"])


class ParameterValidationRequest(BaseModel):
    options: dict[str, Any] = Field(default_factory=dict)
    target: str | None = None
    strict: bool = False


class ParameterBuildRequest(BaseModel):
    options: dict[str, Any] = Field(default_factory=dict)
    target: str | None = None


class ParameterConfigSaveRequest(BaseModel):
    options: dict[str, Any] = Field(default_factory=dict)
    preset: str = "default"


@router.get("/audit/coverage")
async def get_parameter_coverage_audit(
    current_user: User = Depends(get_current_user),
):
    """Retrieve comprehensive parameter coverage audit report across all tools."""
    return parameter_registry.get_coverage_audit()


@router.get("/summary")
async def get_all_parameter_summaries(
    current_user: User = Depends(get_current_user),
):
    """Retrieve concise parameter metrics across all 23 tools."""
    summaries = []
    for s in parameter_registry.list_schemas().values():
        summaries.append({
            "tool_id": s.tool_id,
            "tool_name": s.tool_name,
            "total_parameters": s.total_parameters,
            "boolean_count": s.boolean_count,
            "non_boolean_count": s.non_boolean_count,
            "supported_count": s.supported_count,
            "unsupported_count": s.unsupported_count,
            "is_retired": s.is_retired,
            "groups": s.groups,
        })
    return summaries


class GlobalValidationRequest(BaseModel):
    tool_id: str
    options: dict[str, Any] = Field(default_factory=dict)
    target: str | None = None
    strict: bool = False


@router.post("/validate")
async def validate_parameters_global(
    req: GlobalValidationRequest,
    current_user: User = Depends(get_current_user),
):
    """Validate parameter options for any tool."""
    schema = parameter_registry.get_schema(req.tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{req.tool_id}' not found in parameter registry",
        )
    res = parameter_registry.validate_parameters(
        tool_id=req.tool_id,
        options=req.options,
        target=req.target,
        strict=req.strict,
    )
    return {
        "valid": res.is_valid,
        "is_valid": res.is_valid,
        "errors": res.errors,
        "warnings": res.warnings,
        "sanitized_options": res.sanitized_options,
    }


class GlobalBuildRequest(BaseModel):
    tool_id: str
    target: str | None = None
    options: dict[str, Any] = Field(default_factory=dict)


@router.post("/build")
async def build_arguments_global(
    req: GlobalBuildRequest,
    current_user: User = Depends(get_current_user),
):
    """Build command argument array for any tool."""
    schema = parameter_registry.get_schema(req.tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{req.tool_id}' not found in parameter registry",
        )
    if schema.is_retired:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tool '{req.tool_id}' is retired and prohibited under ReconX pure reconnaissance policy.",
        )
    try:
        built = parameter_registry.build_arguments(
            tool_id=req.tool_id,
            target=req.target,
            options=req.options,
        )
        return {
            "tool_id": req.tool_id,
            "command": built.command_args,
            "command_args": built.command_args,
            "safe_preview": built.safe_preview,
            "redacted_preview": built.redacted_preview,
            "applied_options": built.applied_options,
        }
    except ParameterValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"errors": e.errors},
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get("/{tool_id}", response_model=ToolParameterSchema)
async def get_tool_parameter_schema(
    tool_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve the authoritative parameter schema and controls catalogue for a specific tool."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in parameter registry",
        )
    return schema


@router.get("/{tool_id}/summary")
async def get_tool_parameter_summary(
    tool_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve concise parameter metrics and group breakdown for a tool."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in parameter registry",
        )
    return {
        "tool_id": schema.tool_id,
        "tool_name": schema.tool_name,
        "version": schema.version,
        "total_parameters": schema.total_parameters,
        "boolean_switches": schema.boolean_count,
        "non_boolean_parameters": schema.non_boolean_count,
        "supported_parameters": schema.supported_count,
        "unsupported_parameters": schema.unsupported_count,
        "groups": schema.groups,
    }


@router.post("/{tool_id}/validate", response_model=ValidationResult)
async def validate_tool_parameters(
    tool_id: str,
    req: ParameterValidationRequest,
    current_user: User = Depends(get_current_user),
):
    """Validate options dictionary against tool's parameter constraints."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in parameter registry",
        )
    return parameter_registry.validate_parameters(
        tool_id=tool_id,
        options=req.options,
        target=req.target,
        strict=req.strict,
    )


@router.post("/{tool_id}/build", response_model=BuiltCommand)
async def build_tool_arguments(
    tool_id: str,
    req: ParameterBuildRequest,
    current_user: User = Depends(get_current_user),
):
    """Construct validated command-line argument array and execution previews."""
    schema = parameter_registry.get_schema(tool_id)
    if schema and schema.is_retired:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tool '{tool_id}' is retired and prohibited under ReconX pure reconnaissance policy.",
        )
    try:
        return parameter_registry.build_arguments(
            tool_id=tool_id,
            options=req.options,
            target=req.target,
        )
    except ParameterValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Parameter validation failed: {'; '.join(e.errors)}",
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get("/{tool_id}/config")
async def get_tool_configuration(
    tool_id: str,
    preset: str = Query("default", description="Preset configuration name"),
    current_user: User = Depends(get_current_user),
):
    """Retrieve persisted configuration for a tool."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in parameter registry",
        )
    config = parameter_registry.get_saved_config(tool_id, preset)
    return {
        "tool_id": tool_id,
        "preset": preset,
        "options": config,
    }


@router.put("/{tool_id}/config")
async def save_tool_configuration(
    tool_id: str,
    req: ParameterConfigSaveRequest,
    current_user: User = Depends(require_operator),
):
    """Validate and persist user configuration for a tool (requires operator role)."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in parameter registry",
        )

    val = parameter_registry.validate_parameters(tool_id, req.options)
    if not val.is_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cannot persist invalid configuration: {'; '.join(val.errors)}",
        )

    saved = parameter_registry.save_config(tool_id, req.options, req.preset)
    if not saved:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist configuration for '{tool_id}'",
        )

    return {
        "status": "success",
        "tool_id": tool_id,
        "preset": req.preset,
        "options": val.sanitized_options,
    }


@router.post("/{tool_id}/config/reset")
async def reset_tool_configuration(
    tool_id: str,
    preset: str = Query("default", description="Preset configuration name to reset"),
    current_user: User = Depends(require_operator),
):
    """Reset configuration for a tool back to defaults (requires operator role)."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in parameter registry",
        )

    reset_ok = parameter_registry.reset_config(tool_id, preset)
    return {
        "status": "reset" if reset_ok else "error",
        "tool_id": tool_id,
        "preset": preset,
    }
