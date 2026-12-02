"""
Tool Parameter Configuration Persistence Engine for ReconX V3.0.0.
Stage 5: Local-first persistence for tool options, presets, and migrations.
"""

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("reconx.core.parameters.persistence")


class ParameterPersistenceManager:
    """Manages persistent storage of tool configurations and user presets."""

    def __init__(self, base_dir: str | None = None):
        if base_dir:
            self.storage_dir = Path(base_dir)
        else:
            # Default to standard ReconX user config directory
            cfg_dir = os.environ.get("RECONX_CONFIG_DIR", os.path.expanduser("~/.config/reconx/parameters"))
            self.storage_dir = Path(cfg_dir)

    def _ensure_storage_dir(self) -> None:
        try:
            self.storage_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.warning(f"Could not create storage dir '{self.storage_dir}': {e}. Falling back to /tmp/reconx_params")
            self.storage_dir = Path("/tmp/reconx_params")  # nosec B108
            self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, tool_id: str, preset_name: str = "default") -> Path:
        safe_tool = "".join(c for c in tool_id if c.isalnum() or c in ("-", "_"))
        safe_preset = "".join(c for c in preset_name if c.isalnum() or c in ("-", "_"))
        return self.storage_dir / f"{safe_tool}_{safe_preset}.json"

    def save_tool_config(
        self,
        tool_id: str,
        config: dict[str, Any],
        preset_name: str = "default",
    ) -> bool:
        """Persist a tool's configuration dictionary to disk."""
        try:
            self._ensure_storage_dir()
            file_path = self._get_file_path(tool_id, preset_name)
            data = {
                "schema_version": "3.0.0",
                "tool_id": tool_id,
                "preset_name": preset_name,
                "options": config,
            }
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            logger.debug(f"Saved configuration for '{tool_id}' preset '{preset_name}' to {file_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to save tool config for '{tool_id}': {e}")
            return False

    def load_tool_config(
        self,
        tool_id: str,
        preset_name: str = "default",
    ) -> dict[str, Any]:
        """Load a persisted configuration dictionary, migrating legacy options if detected."""
        file_path = self._get_file_path(tool_id, preset_name)
        if not file_path.exists():
            return {}

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw_options = data.get("options", {})
            return self._migrate_legacy_options(tool_id, raw_options)
        except Exception as e:
            logger.error(f"Failed to load tool config for '{tool_id}': {e}")
            return {}

    def reset_tool_config(self, tool_id: str, preset_name: str = "default") -> bool:
        """Reset configuration by removing saved preset file."""
        file_path = self._get_file_path(tool_id, preset_name)
        if file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"Reset configuration for '{tool_id}' preset '{preset_name}'")
                return True
            except Exception as e:
                logger.error(f"Failed to reset config for '{tool_id}': {e}")
                return False
        return True

    def list_presets(self, tool_id: str) -> list[str]:
        """List all saved presets for a specific tool."""
        presets = []
        prefix = f"{tool_id}_"
        for p in self.storage_dir.glob(f"{prefix}*.json"):
            name = p.stem[len(prefix):]
            if name:
                presets.append(name)
        return presets if presets else ["default"]

    def migrate_legacy_options(self, tool_id: str, options: dict[str, Any]) -> dict[str, Any]:
        """Map legacy keys from Dashboard V1/V2 to standardized Stage 5 parameter IDs."""
        return self._migrate_legacy_options(tool_id, options)

    save_config = save_tool_config
    load_config = load_tool_config
    reset_config = reset_tool_config

    def _migrate_legacy_options(self, tool_id: str, options: dict[str, Any]) -> dict[str, Any]:
        """Map legacy keys from Dashboard V1/V2 to standardized Stage 5 parameter IDs."""
        migrated = dict(options)
        if tool_id == "nmap":
            # Map legacy Dashboard V2 keys: sV -> version_detection, os -> os_detection, sC -> script_scan
            if "sV" in migrated:
                migrated["version_detection"] = migrated.pop("sV")
            if "os" in migrated:
                migrated["os_detection"] = migrated.pop("os")
            if "sC" in migrated:
                migrated["script_scan"] = migrated.pop("sC")
            if "scanType" in migrated:
                migrated["scan_type"] = migrated.pop("scanType")
        return migrated


ConfigurationPersistenceManager = ParameterPersistenceManager

