"""
ReconX Stage 11 — Subdomain Permutations & Alterations REST API Routes.
Exposes endpoints for permutation candidate generation, dry-run previews,
transformation rules management, and semantic token vocabularies.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.core.permutations.coordinator import permutation_coordinator
from reconx.core.permutations.models import (
    PermutationBudget,
    PermutationExecutionResult,
    PermutationPreview,
    PermutationRuleDefinition,
    TokenCategory,
)
from reconx.core.permutations.rules import permutation_rule_registry
from reconx.core.permutations.tokens import token_registry

router = APIRouter(prefix="", tags=["permutations"])


class GeneratePermutationsRequest(BaseModel):
    target: str = Field(..., description="Target domain for permutation generation")
    seeds: Optional[list[str]] = Field(None, description="Discovered seed hostnames")
    active_rules: Optional[list[str]] = Field(None, description="List of rule IDs to execute")
    validate_dns: bool = Field(True, description="Perform live DNS validation")
    filter_wildcards: bool = Field(True, description="Tag and isolate wildcard DNS responses")
    persist: bool = Field(False, description="Persist verified assets to Stage 7 intelligence database")
    project_id: str = Field("default-project", description="Project workspace identifier")
    budget: Optional[PermutationBudget] = Field(None, description="Permutation generation budget")


class PreviewPermutationsRequest(BaseModel):
    target: str = Field(..., description="Target domain for permutation preview")
    seeds: Optional[list[str]] = Field(None, description="Discovered seed hostnames")
    active_rules: Optional[list[str]] = Field(None, description="List of rule IDs to preview")
    budget: Optional[PermutationBudget] = Field(None, description="Permutation generation budget")


class AddTokensRequest(BaseModel):
    category: str = Field(..., description="Semantic category (e.g. environment, service, region)")
    tokens: list[str] = Field(..., description="List of token strings to add")


@router.get("/rules", response_model=list[PermutationRuleDefinition])
async def list_permutation_rules() -> list[PermutationRuleDefinition]:
    """Retrieve catalog of all registered permutation and alteration rules."""
    return permutation_rule_registry.list_rules()


@router.get("/tokens")
async def get_tokens(
    category: Optional[str] = Query(None, description="Optional category filter (environment, service, region, numeric, version)"),
) -> dict[str, list[str]]:
    """Retrieve semantic vocabulary tokens used for candidate permutation generation."""
    categories = [category] if category else ["environment", "service", "region", "numeric", "version"]
    result: dict[str, list[str]] = {}
    for cat in categories:
        result[cat] = token_registry.get_tokens(cat)
    return result


@router.post("/tokens")
async def add_custom_tokens(req: AddTokensRequest) -> dict[str, Any]:
    """Add custom semantic vocabulary tokens to the active registry."""
    token_registry.add_custom_tokens(req.category, req.tokens)
    return {
        "status": "success",
        "category": req.category,
        "added_count": len(req.tokens),
        "total_in_category": len(token_registry.get_tokens(req.category)),
    }


@router.post("/preview", response_model=PermutationPreview)
async def preview_permutations(req: PreviewPermutationsRequest) -> PermutationPreview:
    """Produce a dry-run candidate generation preview without DNS validation."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )

    try:
        return await permutation_coordinator.preview(
            target=req.target.strip(),
            seeds=req.seeds,
            budget=req.budget,
            active_rules=req.active_rules,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Preview generation failed: {str(exc)}",
        )


@router.post("/generate", response_model=PermutationExecutionResult)
async def generate_permutations(req: GeneratePermutationsRequest) -> PermutationExecutionResult:
    """Generate, score, validate, and optionally persist subdomain permutations."""
    if not req.target.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target domain cannot be empty",
        )

    try:
        return await permutation_coordinator.generate_and_validate(
            target=req.target.strip(),
            seeds=req.seeds,
            budget=req.budget,
            active_rules=req.active_rules,
            validate_dns=req.validate_dns,
            filter_wildcards=req.filter_wildcards,
            persist=req.persist,
            project_id=req.project_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Permutation execution failed: {str(exc)}",
        )
