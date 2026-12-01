"""
ReconX Stage 40 — External Intelligence Provider Integration REST API Routes.

Enforces ReconX authentication (`get_current_user` for reads, `require_operator` for
executions, credential vault mutations, toggles, config updates, and cache mutations).
STRICTLY NEVER returns secret values, plaintext keys, or AES ciphertexts to callers,
does not collide with existing `/intelligence`, `/tech-intel`, `/infra-intel`, `/archive`,
`/dns`, `/cloud`, or `/network` routes, and returns exports with `X-Content-Type-Options: nosniff`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.external_intel.catalogue import STAGE40_PROFILES, get_stage40_parameter_schema
from reconx.core.external_intel.models import ExternalIntelSession, QueryType
from reconx.core.external_intel.security import redact_secrets_from_text
from reconx.core.external_intel.service import external_intel_service


router = APIRouter(prefix="", tags=["external-intel"])


class ProviderToggleRequest(BaseModel):
    enabled: bool = True


class ProviderConfigureRequest(BaseModel):
    overrides: Dict[str, Any] = Field(default_factory=dict)


class CredentialSetRequest(BaseModel):
    fields: Dict[str, str] = Field(..., min_length=1)
    label: str = Field(default="default", max_length=128)


class QuotaPauseRequest(BaseModel):
    paused: bool = True


class CacheInvalidateRequest(BaseModel):
    provider_id: Optional[str] = None
    query_type: Optional[str] = None
    normalized_query: Optional[str] = None


class ExternalQueryPlanRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    query_type: QueryType = QueryType.DOMAIN_INFO
    profile: str = Field(default="passive_keyless_public")
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class ExternalEnrichRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    query_type: Optional[QueryType] = None
    profile: str = Field(default="passive_keyless_public")
    explicit_options: Dict[str, Any] = Field(default_factory=dict)
    native_context: Dict[str, Any] = Field(default_factory=dict)


class ExternalDiffRequest(BaseModel):
    baseline_session_id: str = Field(..., min_length=1)
    current_session_id: str = Field(..., min_length=1)


def _require_session(session_id: str) -> ExternalIntelSession:
    sess = external_intel_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="External intelligence session not found")
    return sess


@router.get("/profiles")
async def get_external_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    """Return Stage 40 execution profiles and complete 75-parameter schema."""
    schema = get_stage40_parameter_schema()
    return {
        "profiles": STAGE40_PROFILES,
        "schema_summary": {
            "tool_id": schema.tool_id,
            "version": schema.version,
            "total_parameters": schema.total_parameters,
            "boolean_count": schema.boolean_count,
            "non_boolean_count": schema.non_boolean_count,
            "supported_count": schema.supported_count,
            "groups": schema.groups,
        },
        "parameters": {k: v.model_dump(mode="json") for k, v in schema.parameters.items()},
    }


@router.get("/providers")
async def list_external_providers(
    category: Optional[str] = Query(default=None),
    query_type: Optional[str] = Query(default=None),
    enabled_only: bool = Query(default=False),
    operational_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """List external provider directory with non-secret metadata only."""
    profs = external_intel_service.list_providers(
        category=category,
        query_type=query_type,
        enabled_only=enabled_only,
        operational_only=operational_only,
    )
    return {
        "total": len(profs),
        "providers": [p.model_dump(mode="json") for p in profs],
    }


@router.get("/providers/capabilities")
async def list_provider_capabilities(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    profs = external_intel_service.list_providers()
    return {
        "capabilities": [
            {
                "provider_id": p.provider_id,
                "display_name": p.display_name,
                "category": p.primary_category.value,
                "supported_query_types": [q.value for q in p.supported_query_types],
                "capabilities": [c.model_dump(mode="json") for c in p.capabilities],
            }
            for p in profs
        ]
    }


@router.get("/providers/{provider_id}")
async def get_external_provider(
    provider_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    prof = external_intel_service.get_provider(provider_id)
    if not prof:
        raise HTTPException(status_code=404, detail="External provider not found")
    return prof.model_dump(mode="json")


@router.post("/providers/{provider_id}/toggle")
async def toggle_external_provider(
    provider_id: str,
    body: ProviderToggleRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        prof = external_intel_service.toggle_provider(provider_id, body.enabled)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"provider_id": prof.provider_id, "enabled": prof.enabled, "health_status": prof.health_status.value}


@router.post("/providers/{provider_id}/configure")
async def configure_external_provider(
    provider_id: str,
    body: ProviderConfigureRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        prof = external_intel_service.configure_provider(provider_id, body.overrides)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "provider_id": prof.provider_id,
        "config_version": prof.config_version,
        "config_overrides": prof.config_overrides,
        "has_secrets_exported": False,
    }


@router.get("/providers/{provider_id}/health")
async def get_provider_health(
    provider_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    prof = external_intel_service.get_provider(provider_id)
    if not prof:
        raise HTTPException(status_code=404, detail="External provider not found")
    return {
        "provider_id": prof.provider_id,
        "health_status": prof.health_status.value,
        "last_success_at": prof.last_success_at.isoformat() if prof.last_success_at else None,
        "last_failure_at": prof.last_failure_at.isoformat() if prof.last_failure_at else None,
        "last_error": redact_secrets_from_text(prof.last_error) if prof.last_error else None,
    }


@router.post("/providers/{provider_id}/health-check")
async def trigger_provider_health_check(
    provider_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return await external_intel_service.health_check_provider_async(provider_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/credentials")
async def list_credentials(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    """Return masked credential status list. NEVER exposes raw keys or ciphertexts."""
    return {"credentials": external_intel_service.list_credential_statuses()}


@router.post("/credentials/{provider_id}")
async def set_provider_credential(
    provider_id: str,
    body: CredentialSetRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        ref = external_intel_service.set_credential(provider_id, body.fields, label=body.label)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=redact_secrets_from_text(str(exc)))
    return {
        "provider_id": ref.provider_id,
        "cred_ref_id": ref.cred_ref_id,
        "masked_preview": ref.masked_preview,
        "source_kind": ref.source_kind,
        "key_version": ref.key_version,
        "configured": True,
        "secret_returned": False,
    }


@router.delete("/credentials/{provider_id}")
async def delete_provider_credential(
    provider_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    removed = external_intel_service.delete_credential(provider_id)
    return {"provider_id": provider_id, "deleted": removed}


@router.post("/credentials/{provider_id}/validate")
async def validate_provider_credential(
    provider_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return external_intel_service.validate_credential(provider_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/quotas")
async def list_provider_quotas(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return {"quotas": [q.model_dump(mode="json") for q in external_intel_service.list_quotas()]}


@router.post("/quotas/{provider_id}/pause")
async def pause_provider_quota(
    provider_id: str,
    body: QuotaPauseRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    q = external_intel_service.pause_provider_quota(provider_id, body.paused)
    return q.model_dump(mode="json")


@router.get("/cache")
async def inspect_cache(
    provider_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    entries = external_intel_service.list_cache(provider_id=provider_id, limit=limit)
    return {"total": len(entries), "entries": [e.model_dump(mode="json") for e in entries]}


@router.post("/cache/invalidate")
async def invalidate_cache(
    body: CacheInvalidateRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    qt = QueryType(body.query_type) if body.query_type else None
    cnt = external_intel_service.invalidate_cache(
        provider_id=body.provider_id,
        query_type=qt,
        normalized_query=body.normalized_query,
    )
    return {"invalidated": cnt}


@router.post("/cache/purge")
async def purge_cache(current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    cnt = external_intel_service.purge_cache()
    return {"purged": cnt}


@router.post("/plan")
async def preview_query_plan(
    body: ExternalQueryPlanRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Dry-run query plan & disclosure warning preview without outbound HTTP calls."""
    try:
        plan, disclosures, norm, warn = external_intel_service.plan_query(
            body.target,
            query_type=body.query_type,
            profile=body.profile,
            explicit_overrides=body.explicit_options,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "normalized_identifier": norm,
        "plan": plan.model_dump(mode="json"),
        "disclosures": [d.model_dump(mode="json") for d in disclosures],
        "warnings": warn,
    }


@router.post("/enrich")
async def run_external_enrichment(
    body: ExternalEnrichRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Run external intelligence enrichment respecting all privacy, disclosure & quota gates."""
    try:
        sess = await external_intel_service.enrich_target_async(
            body.target,
            query_type=body.query_type,
            profile=body.profile,
            explicit_overrides=body.explicit_options,
            native_context=body.native_context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=redact_secrets_from_text(str(exc)))
    return sess.model_dump(mode="json")


@router.get("/sessions")
async def list_external_sessions(
    target: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return {"sessions": external_intel_service.list_sessions(target=target, limit=limit)}


@router.get("/sessions/{session_id}")
async def get_external_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return _require_session(session_id).model_dump(mode="json")


@router.post("/sessions/{session_id}/cancel")
async def cancel_external_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    ok = external_intel_service.cancel_session(session_id)
    return {"session_id": session_id, "cancelled": ok}


@router.get("/sessions/{session_id}/results")
async def get_session_results(
    session_id: str,
    provider_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    rows = [r for r in sess.results if not provider_id or r.provider_id == provider_id]
    return {"session_id": session_id, "total": len(rows), "results": [r.model_dump(mode="json") for r in rows]}


@router.get("/sessions/{session_id}/correlations")
async def get_session_correlations(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {"session_id": session_id, "correlations": [c.model_dump(mode="json") for c in sess.correlations]}


@router.get("/sessions/{session_id}/conflicts")
async def get_session_conflicts(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {"session_id": session_id, "conflicts": [c.model_dump(mode="json") for c in sess.conflicts]}


@router.get("/sessions/{session_id}/disclosures")
async def get_session_disclosures(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {"session_id": session_id, "disclosures": [d.model_dump(mode="json") for d in sess.disclosures]}


@router.post("/diff")
async def diff_external_sessions(
    body: ExternalDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        rep = external_intel_service.diff_sessions(body.baseline_session_id, body.current_session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return rep.model_dump(mode="json")


@router.get("/sessions/{session_id}/export")
async def export_external_session(
    session_id: str,
    fmt: str = Query(default="json"),
    current_user: User = Depends(get_current_user),
) -> Response:
    try:
        rendered = external_intel_service.export_session(session_id, fmt=fmt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    media_map = {
        "json": "application/json",
        "markdown": "text/markdown",
        "md": "text/markdown",
        "html": "text/html",
        "csv": "text/csv",
    }
    mt = media_map.get(fmt.lower(), "text/plain")
    return Response(content=rendered, media_type=mt, headers={"X-Content-Type-Options": "nosniff"})
