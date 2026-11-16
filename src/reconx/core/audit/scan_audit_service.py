"""Horizon Stage 400.7 — Audit Event Integrity & Chained Audit Trail Service.

Enforces cryptographic, tamper-evident audit logging across all critical research state changes:
authorization shifts, scope edits, scan creation/execution/cancellation, job retry, configuration
mutations, finding validation verdicts, evidence access, and report generation.
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import AuditLog, Scan, ScanAuditTrail

logger = logging.getLogger("reconx.core.audit.scan_audit_service")


class ScanAuditService:
    """Manages append-only, hash-chained audit logging for scans and research events."""

    @classmethod
    async def record_event(
        cls,
        db: AsyncSession,
        scan_id: str,
        event_type: str,
        actor: str,
        target_object_id: str,
        target_object_type: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> ScanAuditTrail:
        """Append an immutable, hash-chained audit event to the scan audit trail."""
        details = details or {}
        now_ts = datetime.now(timezone.utc)

        # 1. Fetch the latest previous event in this scan's audit trail to get previous_event_hash
        latest_event = await db.scalar(
            select(ScanAuditTrail)
            .where(ScanAuditTrail.scan_id == scan_id)
            .order_by(desc(ScanAuditTrail.created_at))
            .limit(1)
        )
        prev_hash = latest_event.event_hash if latest_event else ("0" * 64)

        # 2. Canonical JSON string of details
        canonical_details = json.dumps(details, sort_keys=True, separators=(",", ":"))

        # 3. Compute deterministic cryptographic event hash
        hash_payload = (
            f"scan:{scan_id}|"
            f"event:{event_type}|"
            f"actor:{actor}|"
            f"obj_type:{target_object_type}|"
            f"obj_id:{target_object_id}|"
            f"details:{canonical_details}|"
            f"prev_hash:{prev_hash}"
        )
        event_hash = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()

        # 4. Create and persist ScanAuditTrail record
        audit_entry = ScanAuditTrail(
            id=str(uuid.uuid4()),
            scan_id=scan_id,
            event_type=event_type,
            actor=actor,
            target_object_id=target_object_id,
            target_object_type=target_object_type,
            action_details_json=canonical_details,
            event_hash=event_hash,
            previous_event_hash=prev_hash,
            is_tamper_evident=True,
            created_at=now_ts,
        )
        db.add(audit_entry)

        # 5. Mirror to legacy AuditLog table for unified workspace audit log queries
        legacy_log = AuditLog(
            action=event_type,
            resource=f"scan_id={scan_id};obj_id={target_object_id};obj_type={target_object_type}",
            ip_address="127.0.0.1",
            timestamp=now_ts,
            details=canonical_details,
        )
        db.add(legacy_log)

        await db.flush()
        logger.info(
            f"Recorded audit event '{event_type}' for scan {scan_id} "
            f"(hash: {event_hash[:16]}..., actor: {actor})"
        )
        return audit_entry

    @classmethod
    async def get_scan_audit_trail(
        cls, db: AsyncSession, scan_id: str
    ) -> List[Dict[str, Any]]:
        """Retrieve chronological audit trail for a scan."""
        records = list(
            (
                await db.scalars(
                    select(ScanAuditTrail)
                    .where(ScanAuditTrail.scan_id == scan_id)
                    .order_by(ScanAuditTrail.created_at.asc())
                )
            ).all()
        )

        return [
            {
                "id": r.id,
                "scan_id": r.scan_id,
                "event_type": r.event_type,
                "actor": r.actor,
                "target_object_id": r.target_object_id,
                "target_object_type": r.target_object_type,
                "details": json.loads(r.action_details_json) if r.action_details_json else {},
                "event_hash": r.event_hash,
                "previous_event_hash": r.previous_event_hash,
                "is_tamper_evident": r.is_tamper_evident,
                "created_at": r.created_at.isoformat() if hasattr(r.created_at, "isoformat") else str(r.created_at),
            }
            for r in records
        ]

    @classmethod
    async def verify_audit_trail_integrity(
        cls, db: AsyncSession, scan_id: str
    ) -> Dict[str, Any]:
        """Verify the cryptographic hash chain of the audit trail to confirm zero tampering."""
        records = list(
            (
                await db.scalars(
                    select(ScanAuditTrail)
                    .where(ScanAuditTrail.scan_id == scan_id)
                    .order_by(ScanAuditTrail.created_at.asc())
                )
            ).all()
        )

        if not records:
            return {
                "scan_id": scan_id,
                "is_valid": True,
                "event_count": 0,
                "tampered_event_id": None,
                "message": "Empty audit trail; no events to verify.",
            }

        expected_prev_hash = "0" * 64
        for r in records:
            # 1. Verify previous hash link
            if r.previous_event_hash != expected_prev_hash:
                return {
                    "scan_id": scan_id,
                    "is_valid": False,
                    "event_count": len(records),
                    "tampered_event_id": r.id,
                    "message": f"Broken chain link at event {r.id}: expected prev_hash {expected_prev_hash[:16]}..., got {r.previous_event_hash[:16]}...",
                }

            # 2. Recompute current hash
            hash_payload = (
                f"scan:{r.scan_id}|"
                f"event:{r.event_type}|"
                f"actor:{r.actor}|"
                f"obj_type:{r.target_object_type}|"
                f"obj_id:{r.target_object_id}|"
                f"details:{r.action_details_json}|"
                f"prev_hash:{r.previous_event_hash}"
            )
            recomputed = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()
            if recomputed != r.event_hash:
                return {
                    "scan_id": scan_id,
                    "is_valid": False,
                    "event_count": len(records),
                    "tampered_event_id": r.id,
                    "message": f"Tampered event payload at event {r.id}: hash mismatch.",
                }

            expected_prev_hash = r.event_hash

        return {
            "scan_id": scan_id,
            "is_valid": True,
            "event_count": len(records),
            "tampered_event_id": None,
            "chain_head_hash": expected_prev_hash,
            "message": f"Cryptographic audit chain verified cleanly across {len(records)} events.",
        }


scan_audit_service = ScanAuditService()
