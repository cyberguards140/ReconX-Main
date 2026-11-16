"""Nuclei Offline Template Intelligence Engine.

Provides offline discovery, YAML validation, version tracking, atomic cache pre-warming,
custom template preservation, and corruption recovery for Nuclei templates without
requiring network connectivity or template execution.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger("reconx.core.tools.nuclei_templates")

# Default discovery search paths
DEFAULT_TEMPLATE_PATHS = [
    os.path.expanduser("~/nuclei-templates"),
    os.path.expanduser("~/.local/nuclei-templates"),
    os.path.expanduser("~/.config/nuclei/templates"),
    "/usr/share/nuclei-templates",
]

DEFAULT_CACHE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "data",
    "nuclei_templates_cache.json",
)

DEFAULT_CUSTOM_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "data",
    "nuclei-templates",
    "custom",
)


@dataclass
class TemplateMetadata:
    id: str
    name: str
    severity: str
    protocol: str
    file_path: str
    tags: list[str] = field(default_factory=list)
    author: str = ""
    description: str = ""
    is_custom: bool = False
    valid: bool = True
    validation_error: str | None = None


@dataclass
class TemplateInventory:
    total_count: int = 0
    valid_count: int = 0
    invalid_count: int = 0
    custom_count: int = 0
    version_hash: str = ""
    cached_at: str = ""
    root_paths: list[str] = field(default_factory=list)
    severity_breakdown: dict[str, int] = field(default_factory=dict)
    protocol_breakdown: dict[str, int] = field(default_factory=dict)
    top_tags: dict[str, int] = field(default_factory=dict)
    is_prewarmed: bool = False


class NucleiTemplateManager:
    """Manages offline Nuclei template discovery, validation, caching, and custom templates."""

    def __init__(
        self,
        template_roots: list[str] | None = None,
        custom_dir: str | None = None,
        cache_path: str | None = None,
    ):
        self.template_roots = template_roots or DEFAULT_TEMPLATE_PATHS
        self.custom_dir = custom_dir or DEFAULT_CUSTOM_DIR
        self.cache_path = cache_path or DEFAULT_CACHE_PATH
        self._inventory: TemplateInventory | None = None
        self._template_index: dict[str, TemplateMetadata] = {}

        # Ensure custom dir exists
        os.makedirs(self.custom_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)

    def resolve_existing_roots(self) -> list[str]:
        """Return list of template root directories that actually exist on the host."""
        roots = [p for p in self.template_roots if os.path.isdir(p)]
        if os.path.isdir(self.custom_dir) and self.custom_dir not in roots:
            roots.append(self.custom_dir)
        return roots

    def get_version_identifier(self) -> str:
        """Compute version fingerprint from .checksum, templates-checksum.txt, or file stats."""
        roots = self.resolve_existing_roots()
        if not roots:
            return "none"

        hasher = hashlib.sha256()
        found_checksum = False
        for root in roots:
            for chk_name in [".checksum", "templates-checksum.txt", "cves.json-checksum.txt"]:
                chk_file = os.path.join(root, chk_name)
                if os.path.isfile(chk_file):
                    try:
                        with open(chk_file, "rb") as f:
                            hasher.update(f.read())
                        found_checksum = True
                    except Exception:
                        pass

        if found_checksum:
            return hasher.hexdigest()[:16]

        # Fallback: hash directory modification timestamps
        for root in roots:
            hasher.update(root.encode("utf-8"))
            try:
                hasher.update(str(os.path.getmtime(root)).encode("utf-8"))
            except OSError:
                pass
        return hasher.hexdigest()[:16]

    def validate_template_file(self, file_path: str, is_custom: bool = False) -> TemplateMetadata:
        """Parse and validate a single YAML template without execution."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
            data = yaml.safe_load(content)
        except Exception as e:
            return TemplateMetadata(
                id=Path(file_path).stem,
                name=Path(file_path).stem,
                severity="unknown",
                protocol="unknown",
                file_path=file_path,
                is_custom=is_custom,
                valid=False,
                validation_error=f"YAML parse error: {e}",
            )

        if not isinstance(data, dict):
            return TemplateMetadata(
                id=Path(file_path).stem,
                name=Path(file_path).stem,
                severity="unknown",
                protocol="unknown",
                file_path=file_path,
                is_custom=is_custom,
                valid=False,
                validation_error="Root YAML document is not a dictionary",
            )

        template_id = str(data.get("id") or "").strip()
        if not template_id:
            return TemplateMetadata(
                id=Path(file_path).stem,
                name=Path(file_path).stem,
                severity="unknown",
                protocol="unknown",
                file_path=file_path,
                is_custom=is_custom,
                valid=False,
                validation_error="Missing required 'id' attribute",
            )

        info = data.get("info")
        if not isinstance(info, dict):
            return TemplateMetadata(
                id=template_id,
                name=template_id,
                severity="unknown",
                protocol="unknown",
                file_path=file_path,
                is_custom=is_custom,
                valid=False,
                validation_error="Missing required 'info' object",
            )

        name = str(info.get("name") or template_id).strip()
        sev_raw = str(info.get("severity") or "info").strip().lower()
        valid_severities = {"info", "low", "medium", "high", "critical"}
        severity = sev_raw if sev_raw in valid_severities else "info"

        # Protocol detection
        protocol = "unknown"
        for proto in ["http", "dns", "ssl", "tcp", "file", "headless", "network", "code", "websocket", "javascript"]:
            if proto in data or proto in file_path.lower():
                protocol = proto
                break

        # Tags extraction
        tags_raw = info.get("tags")
        tags: list[str] = []
        if isinstance(tags_raw, list):
            tags = [str(t).strip().lower() for t in tags_raw if t]
        elif isinstance(tags_raw, str):
            tags = [t.strip().lower() for t in tags_raw.split(",") if t.strip()]

        author = str(info.get("author") or "").strip()
        desc = str(info.get("description") or "").strip()

        return TemplateMetadata(
            id=template_id,
            name=name,
            severity=severity,
            protocol=protocol,
            file_path=file_path,
            tags=tags,
            author=author,
            description=desc[:500],
            is_custom=is_custom,
            valid=True,
            validation_error=None,
        )

    def build_inventory(self, max_samples: int | None = None) -> TemplateInventory:
        """Scan offline directories and compile structured inventory metadata."""
        roots = self.resolve_existing_roots()
        version_hash = self.get_version_identifier()

        severities: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0, "unknown": 0}
        protocols: dict[str, int] = {}
        tag_counts: dict[str, int] = {}

        total_count = 0
        valid_count = 0
        invalid_count = 0
        custom_count = 0
        self._template_index.clear()

        for root in roots:
            is_custom_root = os.path.abspath(root) == os.path.abspath(self.custom_dir)
            for dirpath, _, filenames in os.walk(root):
                for fn in filenames:
                    if fn.endswith((".yaml", ".yml")):
                        total_count += 1
                        file_path = os.path.join(dirpath, fn)
                        meta = self.validate_template_file(file_path, is_custom=is_custom_root)

                        if meta.valid:
                            valid_count += 1
                            severities[meta.severity] = severities.get(meta.severity, 0) + 1
                            protocols[meta.protocol] = protocols.get(meta.protocol, 0) + 1
                            for t in meta.tags:
                                tag_counts[t] = tag_counts.get(t, 0) + 1
                        else:
                            invalid_count += 1
                            severities["unknown"] += 1

                        if is_custom_root:
                            custom_count += 1

                        self._template_index[meta.id] = meta
                        if max_samples and total_count >= max_samples:
                            break
                if max_samples and total_count >= max_samples:
                    break

        sorted_tags = dict(sorted(tag_counts.items(), key=lambda item: item[1], reverse=True)[:50])

        inv = TemplateInventory(
            total_count=total_count,
            valid_count=valid_count,
            invalid_count=invalid_count,
            custom_count=custom_count,
            version_hash=version_hash,
            cached_at=datetime.now(timezone.utc).isoformat(),
            root_paths=roots,
            severity_breakdown=severities,
            protocol_breakdown=protocols,
            top_tags=sorted_tags,
            is_prewarmed=True,
        )
        self._inventory = inv
        return inv

    def save_cache(self) -> None:
        """Atomically persist inventory metadata to cache file to prevent corruption."""
        if not self._inventory:
            return

        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
        tmp_path = f"{self.cache_path}.tmp.{os.getpid()}"
        data = asdict(self._inventory)

        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())

        os.replace(tmp_path, self.cache_path)
        logger.info(f"Persisted Nuclei template inventory cache ({self._inventory.total_count} templates)")

    def load_cache(self, force_refresh: bool = False) -> TemplateInventory:
        """Load inventory from cache, automatically recovering if corrupt."""
        if force_refresh or not os.path.isfile(self.cache_path):
            inv = self.build_inventory()
            self.save_cache()
            return inv

        try:
            with open(self.cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            inv = TemplateInventory(
                total_count=data.get("total_count", 0),
                valid_count=data.get("valid_count", 0),
                invalid_count=data.get("invalid_count", 0),
                custom_count=data.get("custom_count", 0),
                version_hash=data.get("version_hash", ""),
                cached_at=data.get("cached_at", ""),
                root_paths=data.get("root_paths", []),
                severity_breakdown=data.get("severity_breakdown", {}),
                protocol_breakdown=data.get("protocol_breakdown", {}),
                top_tags=data.get("top_tags", {}),
                is_prewarmed=data.get("is_prewarmed", False),
            )
            self._inventory = inv
            return inv
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning(f"Corrupt Nuclei template cache detected ({exc}). Recovering with atomic rebuild...")
            # Quarantine corrupt cache
            corrupt_dest = f"{self.cache_path}.corrupt.{int(time.time())}"
            try:
                shutil.copyfile(self.cache_path, corrupt_dest)
            except OSError:
                pass

            inv = self.build_inventory()
            self.save_cache()
            return inv

    def preserve_custom_template(self, template_id: str, yaml_content: str) -> TemplateMetadata:
        """Store or update a custom user template in the protected custom directory."""
        clean_id = "".join(c for c in template_id if c.isalnum() or c in ("-", "_")).strip()
        if not clean_id:
            raise ValueError("Invalid custom template ID: must contain alphanumeric characters")

        target_file = os.path.join(self.custom_dir, f"{clean_id}.yaml")
        tmp_file = f"{target_file}.tmp.{os.getpid()}"

        with open(tmp_file, "w", encoding="utf-8") as f:
            f.write(yaml_content)
            f.flush()
            os.fsync(f.fileno())

        os.replace(tmp_file, target_file)

        meta = self.validate_template_file(target_file, is_custom=True)
        if not meta.valid:
            os.remove(target_file)
            raise ValueError(f"Custom template validation failed: {meta.validation_error}")

        self._template_index[meta.id] = meta
        if self._inventory:
            self._inventory.custom_count += 1
            self._inventory.total_count += 1
            self._inventory.valid_count += 1
            self._inventory.severity_breakdown[meta.severity] = (
                self._inventory.severity_breakdown.get(meta.severity, 0) + 1
            )
            self.save_cache()

        logger.info(f"Preserved custom template '{meta.id}' ({meta.severity}) in {target_file}")
        return meta

    def get_template(self, template_id: str) -> TemplateMetadata | None:
        """Lookup template metadata by ID."""
        return self._template_index.get(template_id)

    def get_summary(self) -> dict[str, Any]:
        """Return high-level template intelligence summary for cockpit telemetry."""
        if not self._inventory:
            self.load_cache()
        inv = self._inventory or TemplateInventory()
        return {
            "template_count": inv.total_count,
            "valid_templates": inv.valid_count,
            "invalid_templates": inv.invalid_count,
            "custom_templates": inv.custom_count,
            "version_hash": inv.version_hash,
            "cached_at": inv.cached_at,
            "is_prewarmed": inv.is_prewarmed,
            "root_paths": inv.root_paths,
            "severity_breakdown": inv.severity_breakdown,
            "top_protocols": inv.protocol_breakdown,
        }


# Global shared manager instance
nuclei_template_manager = NucleiTemplateManager()
