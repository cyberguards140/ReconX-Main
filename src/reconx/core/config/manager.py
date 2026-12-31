"""ReconX Unified Configuration Manager.

Provides hierarchical loading, schema validation, profile selection, environment variable
overrides, and runtime inspection for all ReconX configuration files.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger("reconx.core.config.manager")


class ReconXConfigManager:
    """Manages the ReconX configuration directory, modular yaml files, and execution profiles."""

    def __init__(self, config_dir: Path | str | None = None):
        if config_dir:
            self.config_dir = Path(config_dir).resolve()
        else:
            # Auto-detect config directory across cwd, repo checkout, and wheel share/reconx
            from reconx.core.paths import DEFAULT_CONFIG_DIR

            candidates = [
                Path("config").resolve(),
                DEFAULT_CONFIG_DIR,
                Path(__file__).resolve().parents[4] / "config",
                Path(__file__).resolve().parents[3] / "config",
                Path(__file__).resolve().parents[3] / "ReconX" / "config",
            ]
            self.config_dir = DEFAULT_CONFIG_DIR if (DEFAULT_CONFIG_DIR / "config.yaml").exists() else candidates[0]
            for c in candidates:
                if c.exists() and (c / "config.yaml").exists():
                    self.config_dir = c
                    break

    def get_path(self) -> str:
        """Return the absolute path of the active configuration directory."""
        return str(self.config_dir)

    def load_file(self, filename: str) -> dict[str, Any]:
        """Load an individual YAML configuration file from config directory."""
        p = self.config_dir / filename
        if not p.exists():
            return {}
        try:
            with open(p, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            logger.error(f"Error loading {p}: {e}")
            return {}

    def load_all(self) -> dict[str, Any]:
        """Load and merge all modular configuration files into a unified dictionary."""
        merged: dict[str, Any] = {
            "config_dir": str(self.config_dir),
            "app": {},
            "defaults": {},
            "tools": {},
            "recon": {},
            "network": {},
            "web": {},
            "crawler": {},
            "fuzzing": {},
            "intelligence": {},
            "reporting": {},
            "workflows": {},
            "profiles": {},
        }

        # 1. Base config.yaml
        base_cfg = self.load_file("config.yaml")
        merged.update(base_cfg)

        # 2. Modular configuration files
        modules = {
            "defaults": "defaults.yaml",
            "tools": "tools.yaml",
            "recon": "recon.yaml",
            "network": "network.yaml",
            "web": "web.yaml",
            "crawler": "crawler.yaml",
            "fuzzing": "fuzzing.yaml",
            "intelligence": "intelligence.yaml",
            "reporting": "reporting.yaml",
            "workflows": "workflows.yaml",
        }
        for sec, fname in modules.items():
            loaded = self.load_file(fname)
            if loaded:
                merged[sec] = loaded.get(sec, loaded)

        # 3. Environment Variable Overrides
        if os.getenv("RECONX_LOG_LEVEL"):
            if "app" not in merged:
                merged["app"] = {}
            merged["app"]["log_level"] = os.getenv("RECONX_LOG_LEVEL")
        if os.getenv("RECONX_ACTIVE_PROFILE"):
            merged["active_profile"] = os.getenv("RECONX_ACTIVE_PROFILE")
        if os.getenv("RECONX_CONCURRENCY"):
            try:
                merged["defaults"]["global_concurrency"] = int(os.getenv("RECONX_CONCURRENCY", "20"))
            except ValueError:
                pass

        # 4. Available profiles
        merged["profiles"] = self.list_profiles()

        return merged

    def get_authorized_lab_cidrs(self) -> list[str]:
        """Retrieve explicitly authorized lab CIDRs from safety.authorized_lab_cidrs or environment."""
        env_override = os.getenv("RECONX_AUTHORIZED_LAB_CIDRS")
        if env_override:
            return [c.strip() for c in env_override.split(",") if c.strip()]
        defs = self.load_file("defaults.yaml")
        safety = defs.get("safety", {})
        cidrs = safety.get("authorized_lab_cidrs", [])
        if isinstance(cidrs, list):
            return [str(c).strip() for c in cidrs if str(c).strip()]
        return []

    def list_profiles(self) -> list[str]:
        """List all available profile names in config/profiles/."""
        profiles_dir = self.config_dir / "profiles"
        if not profiles_dir.exists():
            return ["passive", "standard", "deep", "custom"]
        return sorted([p.stem for p in profiles_dir.glob("*.yaml")])

    def get_profile(self, name: str) -> dict[str, Any]:
        """Load an execution profile by name."""
        clean_name = name.lower().strip()
        prof_file = self.config_dir / "profiles" / f"{clean_name}.yaml"
        if not prof_file.exists():
            raise FileNotFoundError(f"ReconX profile '{name}' not found at {prof_file}")
        with open(prof_file, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def load_profile(self, name: str) -> dict[str, Any]:
        """Load unified configuration overlaid with a specific execution profile."""
        base = self.load_all()
        prof = self.get_profile(name)
        base["active_profile"] = name
        base["profile_details"] = prof
        for k, v in prof.items():
            if isinstance(v, dict) and k in base and isinstance(base[k], dict):
                base[k].update(v)
            else:
                base[k] = v
        return base

    def validate_all(self) -> tuple[bool, list[str], list[str]]:
        """Validate all configuration files against schema, safety boundaries, and syntax."""
        errors: list[str] = []
        warnings: list[str] = []

        if not self.config_dir.exists():
            errors.append(f"Configuration directory does not exist: {self.config_dir}")
            return False, errors, warnings

        required_files = [
            "config.yaml",
            "defaults.yaml",
            "tools.yaml",
            "recon.yaml",
            "network.yaml",
            "web.yaml",
            "crawler.yaml",
            "fuzzing.yaml",
            "intelligence.yaml",
            "reporting.yaml",
            "workflows.yaml",
        ]
        for rf in required_files:
            fp = self.config_dir / rf
            if not fp.exists():
                warnings.append(f"Optional module file missing: {rf} (using system defaults)")
            else:
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        data = yaml.safe_load(f)
                    if data is None:
                        warnings.append(f"Empty configuration file: {rf}")
                except Exception as e:
                    errors.append(f"YAML Syntax error in {rf}: {e}")

        # Safety boundary checks
        fuzz_data = self.load_file("fuzzing.yaml")
        fuzz_cfg = fuzz_data.get("fuzzing", fuzz_data)
        allowed_methods = fuzz_cfg.get("allowed_methods", ["GET", "HEAD"])
        for m in allowed_methods:
            if m.upper() not in ("GET", "HEAD"):
                errors.append(f"Prohibited method '{m}' in fuzzing.yaml: only GET and HEAD permitted.")

        net_data = self.load_file("network.yaml")
        net_cfg = net_data.get("network", net_data)
        max_ports = net_cfg.get("max_ports", 1000)
        if max_ports > 1000:
            errors.append(f"Network max_ports exceeds safe threshold (1000): {max_ports}")

        return (len(errors) == 0), errors, warnings

    def show(self, section: str | None = None) -> dict[str, Any]:
        """Return the effective configuration, optionally filtered by section."""
        all_cfg = self.load_all()
        if section:
            sec_clean = section.lower().strip()
            if sec_clean in all_cfg:
                return {sec_clean: all_cfg[sec_clean]}
            return {}
        return all_cfg

    def edit(self, key_path: str, value: Any) -> bool:
        """Edit a key in config.yaml safely."""
        cfg_file = self.config_dir / "config.yaml"
        if not cfg_file.exists():
            return False
        with open(cfg_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        # Support dot-notation keys (e.g. "app.log_level")
        keys = key_path.split(".")
        target = data
        for k in keys[:-1]:
            if k not in target or not isinstance(target[k], dict):
                target[k] = {}
            target = target[k]
        target[keys[-1]] = value

        with open(cfg_file, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, default_flow_style=False)
        return True


config_manager = ReconXConfigManager()
