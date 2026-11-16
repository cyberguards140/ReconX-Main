"""Horizon Stage 400.8 — Backup & Disaster Recovery API Router.

Provides endpoints for creating, verifying, listing, and safely restoring consistent
local backups with staged unpacking, automated rollback, and retention management.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.database.session import get_db
from reconx.core.operations.backup import (
    BackupError,
    BackupIntegrityError,
    BackupManager,
    BackupRestorationError,
    BackupSecurityError,
    BackupValidationError,
)

router = APIRouter(prefix="/backups", tags=["backups"])


class CreateBackupRequest(BaseModel):
    include_db: bool = Field(True, description="Include consistent SQLite online database backup")
    include_evidence: bool = Field(True, description="Include raw process logs and finding evidence")
    include_ledgers: bool = Field(True, description="Include stage intelligence JSON ledgers")
    custom_archive_name: Optional[str] = Field(None, description="Optional custom archive name")


class RestoreBackupRequest(BaseModel):
    confirm: bool = Field(..., description="Must explicitly be true to confirm restoration")
    confirmation_phrase: str = Field(..., description="Must equal 'CONFIRM-RESTORE' to prevent accidental execution")
    restore_db: bool = Field(False, description="Whether to restore database")
    restore_evidence: bool = Field(True, description="Whether to restore file evidence")


class RetentionCleanupRequest(BaseModel):
    keep_verified_count: int = Field(5, ge=1, le=50, description="Number of verified backups to retain")


def _get_backup_manager() -> BackupManager:
    return BackupManager()


@router.get("", summary="List all platform backup archives")
async def list_backups(
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve list of all available backup archives with their manifest and verification state."""
    mgr = _get_backup_manager()
    backups = mgr.list_backups()
    return {
        "status": "success",
        "count": len(backups),
        "backups": backups,
    }


@router.post("", summary="Create a consistent platform backup")
async def create_backup(
    payload: CreateBackupRequest,
    user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Trigger creation of a consistent backup of database, evidence, and configuration."""
    mgr = _get_backup_manager()
    try:
        result = mgr.create_backup(
            include_db=payload.include_db,
            include_evidence=payload.include_evidence,
            include_ledgers=payload.include_ledgers,
            custom_archive_name=payload.custom_archive_name,
        )
        return {
            "status": "success",
            "message": "Backup created successfully with verified integrity",
            "backup": result,
        }
    except BackupSecurityError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except BackupError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/storage/stats", summary="Inspect backup storage footprint")
async def get_storage_stats(
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Inspect backup storage footprint, total bytes, and retention status."""
    mgr = _get_backup_manager()
    backups = mgr.list_backups()
    total_bytes = sum(b.get("size_bytes", 0) for b in backups)
    return {
        "backup_count": len(backups),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "backup_directory": str(mgr.backup_dir),
        "verified_count": sum(1 for b in backups if b.get("state") == "INTEGRITY_VERIFIED"),
    }


@router.get("/history/restores", summary="Inspect restoration history")
async def get_restoration_history(
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Inspect the chronological restoration history ledger."""
    mgr = _get_backup_manager()
    history_file = mgr.base_dir / "data" / "restoration_history.json"
    history = []
    if history_file.exists():
        try:
            with open(history_file, "r", encoding="utf-8") as hf:
                history = json.load(hf)
        except Exception:
            history = []
    return {
        "status": "success",
        "count": len(history),
        "history": history,
    }


@router.get("/{backup_id}", summary="Get backup details and manifest")
async def get_backup_details(
    backup_id: str,
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve full manifest metadata and file inventory for a specific backup."""
    mgr = _get_backup_manager()
    # Resolve archive
    target_zip = mgr.backup_dir / f"{backup_id}.zip"
    if not target_zip.exists():
        target_zip = mgr.backup_dir / backup_id
        if not target_zip.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup archive not found")

    manifest_path = target_zip.parent / f"{target_zip.stem}_manifest.json"
    manifest = {}
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as mf:
            manifest = json.load(mf)

    return {
        "backup_id": backup_id,
        "archive_path": str(target_zip),
        "size_bytes": target_zip.stat().st_size,
        "has_manifest": manifest_path.exists(),
        "manifest": manifest,
    }


@router.post("/{backup_id}/verify", summary="Verify backup integrity")
async def verify_backup(
    backup_id: str,
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Deep verification of backup archive, file checksums, and SQLite database integrity."""
    mgr = _get_backup_manager()
    target_zip = mgr.backup_dir / f"{backup_id}.zip"
    if not target_zip.exists():
        target_zip = mgr.backup_dir / backup_id
        if not target_zip.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup archive not found")

    try:
        is_valid = mgr.verify_backup(target_zip, deep_verify=True)
        return {
            "status": "success",
            "backup_id": backup_id,
            "is_valid": is_valid,
            "integrity_status": "VERIFIED",
            "message": "Archive structure, file checksums, and database integrity verified successfully",
        }
    except BackupIntegrityError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))
    except BackupError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{backup_id}/readiness", summary="Check restoration readiness")
async def check_restoration_readiness(
    backup_id: str,
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Perform pre-flight verification to evaluate whether backup can be safely restored."""
    mgr = _get_backup_manager()
    target_zip = mgr.backup_dir / f"{backup_id}.zip"
    if not target_zip.exists():
        target_zip = mgr.backup_dir / backup_id
        if not target_zip.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup archive not found")

    readiness = mgr.check_restoration_readiness(target_zip)
    return {
        "backup_id": backup_id,
        **readiness,
    }


@router.post("/{backup_id}/restore", summary="Execute safe staged restoration")
async def restore_backup(
    backup_id: str,
    payload: RestoreBackupRequest,
    user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Safely restore a backup using staged staging and automatic rollback protection."""
    if not payload.confirm or payload.confirmation_phrase != "CONFIRM-RESTORE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Restoration requires confirm=true and confirmation_phrase='CONFIRM-RESTORE'",
        )

    mgr = _get_backup_manager()
    target_zip = mgr.backup_dir / f"{backup_id}.zip"
    if not target_zip.exists():
        target_zip = mgr.backup_dir / backup_id
        if not target_zip.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup archive not found")

    try:
        result = mgr.restore_backup(
            archive_path=target_zip,
            restore_db=payload.restore_db,
            restore_evidence=payload.restore_evidence,
        )
        return {
            "status": "success",
            "message": "Backup restored successfully with verified state",
            "result": result,
        }
    except BackupRestorationError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
    except BackupSecurityError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except BackupError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))


@router.post("/retention/cleanup", summary="Apply retention policy cleanup")
async def cleanup_retention(
    payload: RetentionCleanupRequest,
    user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Enforce retention cleanup while strictly preserving the last known-good backup."""
    mgr = _get_backup_manager()
    result = mgr.apply_retention_policy(keep_verified_count=payload.keep_verified_count)
    return {
        "status": "success",
        "retention_result": result,
    }
