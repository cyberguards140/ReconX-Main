"""
Evidence preservation and execution reproducibility package for ReconX Stage 6.
Ensures zero-loss audit trails, cryptographic integrity verification, and secret masking.
"""

from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import platform
import shlex
from typing import Any
from pydantic import BaseModel, Field

logger = logging.getLogger("reconx.core.execution.evidence")

DEFAULT_EVIDENCE_DIR = Path("data/evidence")
SENSITIVE_PATTERNS = [
    re_compiled := __import__("re").compile(p, __import__("re").IGNORECASE)
    for p in [
        r"(Bearer\s+)[A-Za-z0-9_\-\.]+",
        r"(api[_-]?key[=:\s]+)[^\s&]+",
        r"(token[=:\s]+)[^\s&]+",
        r"(secret[=:\s]+)[^\s&]+",
        r"(password[=:\s]+)[^\s&]+",
        r"(-H\s+['\"]?authorization:\s*)[^'\"]+",
    ]
]


class ExecutionManifest(BaseModel):
    """Immutable audit record and reproducibility specification for a completed tool execution."""

    execution_id: str
    tool_id: str
    target: str
    command_sanitized: list[str]
    reproducibility_command: str
    exit_code: int
    duration_seconds: float
    status: str
    started_at: datetime
    completed_at: datetime
    raw_output_path: str
    raw_output_sha256: str
    truncated: bool = False
    total_stdout_bytes: int = 0
    total_stderr_bytes: int = 0
    assets_extracted: int = 0
    findings_extracted: int = 0
    environment: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvidenceManager:
    """Manages raw telemetry archiving, SHA-256 verification, and manifest generation."""

    def __init__(self, base_dir: Path | str = DEFAULT_EVIDENCE_DIR):
        self.base_dir = Path(base_dir)
        self.raw_dir = self.base_dir / "raw_outputs"
        self.manifest_dir = self.base_dir / "manifests"

    def _ensure_directories(self) -> None:
        """Create evidence storage directories with owner-restricted permissions (0o700)."""
        for d in (self.base_dir, self.raw_dir, self.manifest_dir):
            d.mkdir(parents=True, exist_ok=True)
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass

    @classmethod
    def mask_sensitive_tokens(cls, tokens: list[str]) -> list[str]:
        """Redact API keys, tokens, and authorization headers from token array."""
        masked: list[str] = []
        skip_next = False
        sensitive_flags = {"--token", "-t", "--api-key", "-key", "--password", "-p"}

        for i, token in enumerate(tokens):
            if skip_next:
                masked.append("***REDACTED***")
                skip_next = False
                continue

            if token.lower() in sensitive_flags:
                masked.append(token)
                skip_next = True
                continue

            token_str = token
            for pattern in SENSITIVE_PATTERNS:
                token_str = pattern.sub(r"\1***REDACTED***", token_str)
            masked.append(token_str)
        return masked

    @classmethod
    def generate_reproducibility_command(cls, tokens: list[str]) -> str:
        """Build safe, shell-quoted command line string from token array."""
        masked = cls.mask_sensitive_tokens(tokens)
        return " ".join(shlex.quote(t) for t in masked)

    def persist_evidence(
        self,
        execution_id: str,
        tool_id: str,
        target: str,
        command_tokens: list[str],
        exit_code: int,
        duration_seconds: float,
        status: str,
        started_at: datetime,
        completed_at: datetime,
        raw_output: str,
        raw_output_path: str | None = None,
        raw_sha256: str | None = None,
        truncated: bool = False,
        assets_count: int = 0,
        findings_count: int = 0,
        metadata: dict[str, Any] | None = None,
    ) -> ExecutionManifest:
        """Write raw output (if not already written) and emit cryptographic manifest."""
        self._ensure_directories()

        if raw_output_path:
            import tempfile
            candidate_raw = Path(os.path.realpath(raw_output_path))
            allowed_roots = [
                Path(os.path.realpath(self.base_dir)),
                Path(os.path.realpath(tempfile.gettempdir())),
            ]
            if not any(
                candidate_raw == root or root in candidate_raw.parents
                for root in allowed_roots
            ):
                raise ValueError(
                    f"Evidence raw_output_path '{raw_output_path}' resolves outside allowed evidence directories"
                )
            target_file = candidate_raw
        else:
            target_file = self.raw_dir / f"{execution_id}.log"
        sha = raw_sha256

        # Write raw output if target file does not exist
        if not target_file.exists() or not sha:
            data_bytes = raw_output.encode("utf-8", errors="replace")
            with open(target_file, "wb") as f:
                f.write(data_bytes)
            try:
                os.chmod(target_file, 0o600)
            except OSError:
                pass
            sha = hashlib.sha256(data_bytes).hexdigest()

        sanitized_tokens = self.mask_sensitive_tokens(command_tokens)
        repro_cmd = self.generate_reproducibility_command(command_tokens)

        manifest = ExecutionManifest(
            execution_id=execution_id,
            tool_id=tool_id,
            target=target,
            command_sanitized=sanitized_tokens,
            reproducibility_command=repro_cmd,
            exit_code=exit_code,
            duration_seconds=duration_seconds,
            status=status,
            started_at=started_at,
            completed_at=completed_at,
            raw_output_path=str(target_file.absolute()),
            raw_output_sha256=sha,
            truncated=truncated,
            total_stdout_bytes=len(raw_output.encode("utf-8", errors="replace")),
            total_stderr_bytes=0,
            assets_extracted=assets_count,
            findings_extracted=findings_count,
            environment={
                "os": platform.system(),
                "release": platform.release(),
                "arch": platform.machine(),
                "python_version": platform.python_version(),
            },
            metadata=metadata or {},
        )

        manifest_file = self.manifest_dir / f"{execution_id}.json"
        with open(manifest_file, "w", encoding="utf-8") as f:
            f.write(manifest.model_dump_json(indent=2))
        try:
            os.chmod(manifest_file, 0o600)
        except OSError:
            pass

        return manifest

    def get_manifest(self, execution_id: str) -> ExecutionManifest | None:
        """Read manifest by execution ID."""
        manifest_file = self.manifest_dir / f"{execution_id}.json"
        if not manifest_file.exists():
            return None
        try:
            with open(manifest_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return ExecutionManifest(**data)
        except Exception as e:
            logger.warning(f"Failed to read manifest for {execution_id}: {e}")
            return None


evidence_manager = EvidenceManager()
