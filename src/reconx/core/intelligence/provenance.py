"""
Authoritative Provenance, Audit Lineage & Sensitive Redaction Engine for Stage 7.
Provides cryptographic evidence verification, parameter fingerprinting, and credential scrubbing.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
from pathlib import Path
import re
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.intelligence.models import UnifiedProvenanceRecord

logger = logging.getLogger("reconx.core.intelligence.provenance")

# Sensitive key patterns to redact in parameter/metadata dictionaries
SENSITIVE_KEY_PATTERN = re.compile(
    r"(?i)(password|passwd|secret|token|api_?key|apikey|auth|bearer|credential|cookie|access_?token|private_?key)"
)

# Common credential patterns in strings (JWTs, AWS keys, generic bearer tokens, private keys)
JWT_PATTERN = re.compile(r"eyJ[a-zA-Z0-9_\-]+\.[a-zA-Z0-9_\-]+\.[a-zA-Z0-9_\-]+")
BEARER_PATTERN = re.compile(r"(?i)bearer\s+[a-zA-Z0-9_\-\.~+/]+=*")
AWS_KEY_PATTERN = re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")
GENERIC_SECRET_PATTERN = re.compile(r"(?i)(?:secret|token|password|key)\s*[:=]\s*['\"]?([a-zA-Z0-9_\-\.!@#$%^&*()]{8,})['\"]?")


class SensitiveDataScrubber:
    """Rigorous scrubbing of secrets, credentials, and authentication tokens."""

    @classmethod
    def redact(cls, data: Any) -> Any:
        """Recursively redact sensitive information across dicts, lists, and strings."""
        if data is None:
            return None
        if isinstance(data, dict):
            sanitized: dict[str, Any] = {}
            for k, v in data.items():
                if isinstance(k, str) and SENSITIVE_KEY_PATTERN.search(k):
                    sanitized[k] = "[REDACTED]"
                else:
                    sanitized[k] = cls.redact(v)
            return sanitized
        elif isinstance(data, list):
            return [cls.redact(item) for item in data]
        elif isinstance(data, str):
            s = data
            s = JWT_PATTERN.sub("[REDACTED_JWT]", s)
            s = BEARER_PATTERN.sub("Bearer [REDACTED]", s)
            s = AWS_KEY_PATTERN.sub("[REDACTED_AWS_KEY]", s)
            s = GENERIC_SECRET_PATTERN.sub(lambda m: m.group(0).split(":")[0] + ": [REDACTED]" if ":" in m.group(0) else m.group(0).split("=")[0] + "=[REDACTED]", s)
            return s
        return data


class ProvenanceManager:
    """Manages creation, parameter fingerprinting, integrity sealing, and verification of intelligence provenance."""

    @staticmethod
    def compute_parameter_fingerprint(params: dict[str, Any] | None) -> str:
        """
        Compute deterministic SHA-256 fingerprint for a configuration parameter set.
        Scans and redacts sensitive data prior to hashing to ensure consistent fingerprints
        without leaking confidential values into cryptographic digests.
        """
        if not params:
            return hashlib.sha256(b"{}").hexdigest()

        cleaned_params = SensitiveDataScrubber.redact(params)
        canonical_json = json.dumps(
            cleaned_params,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            default=str,
        )
        return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    @staticmethod
    def compute_file_sha256(file_path: Path | str) -> str:
        """Compute SHA-256 checksum of raw evidence log or artifact on disk."""
        path = Path(file_path)
        if not path.is_file():
            return ""
        hasher = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    @classmethod
    def create_provenance_record(
        cls,
        project_id: str,
        source_tool: str,
        observation_id: str | None = None,
        asset_id: str | None = None,
        source_tool_version: str | None = None,
        adapter_version: str | None = None,
        execution_id: str | None = None,
        collection_method: str = "DIRECT_ADAPTER_EXECUTION",
        target_scope: str = "IN_SCOPE",
        parameters: dict[str, Any] | None = None,
        raw_evidence_path: str | None = None,
        raw_evidence_sha256: str | None = None,
    ) -> UnifiedProvenanceRecord:
        """Construct and seal a UnifiedProvenanceRecord with parameter fingerprint and evidence hash."""
        fp = cls.compute_parameter_fingerprint(parameters)

        sha = raw_evidence_sha256
        if raw_evidence_path and not sha:
            sha = cls.compute_file_sha256(raw_evidence_path)

        return UnifiedProvenanceRecord(
            project_id=project_id,
            observation_id=observation_id,
            asset_id=asset_id,
            source_tool=source_tool,
            source_tool_version=source_tool_version,
            adapter_version=adapter_version,
            execution_id=execution_id,
            collection_method=collection_method,
            target_scope=target_scope,
            parameter_fingerprint=fp,
            raw_evidence_path=raw_evidence_path,
            raw_evidence_sha256=sha or None,
        )

    @classmethod
    async def seal_and_save(
        cls,
        session: AsyncSession,
        record: UnifiedProvenanceRecord,
    ) -> UnifiedProvenanceRecord:
        """Persist provenance record to database within active transaction."""
        session.add(record)
        await session.flush()
        return record

    @classmethod
    def verify_evidence_integrity(cls, record: UnifiedProvenanceRecord) -> bool:
        """
        Verify that raw evidence on disk matches recorded SHA-256 checksum.
        Returns True if matched, False if missing or modified.
        """
        if not record.raw_evidence_path or not record.raw_evidence_sha256:
            return False
        current_sha = cls.compute_file_sha256(record.raw_evidence_path)
        return current_sha == record.raw_evidence_sha256
