import logging
from pathlib import Path

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.plugins.base import PluginResult, ReconXPlugin
from reconx.core.plugins.exceptions import PluginError
from reconx.core.plugins.executor import PluginExecutor
from reconx.core.plugins.loader import PluginLoader
from reconx.core.plugins.registry import PluginRegistry
from reconx.core.plugins.sandbox import PluginSandbox

logger = logging.getLogger(__name__)

DEFAULT_PLUGIN_DIR = str(Path(__file__).resolve().parent.parent.parent / "plugins")


class PluginManager:
    def __init__(self, plugin_dir: str = DEFAULT_PLUGIN_DIR):
        self.registry = PluginRegistry(plugin_dir)
        self.plugins: dict[str, type[ReconXPlugin]] = {}
        self.metadata: dict[str, dict] = {}

    def list_plugins(self) -> list[dict]:
        return list(self.metadata.values())

    def load_plugin(self, name: str) -> None:
        # Find the plugin dir
        plugin_paths = self.registry.discover_plugins()
        target_path = None
        for p in plugin_paths:
            try:
                with open(p, encoding="utf-8") as f:
                    meta = yaml.safe_load(f)
                    if meta.get("name") == name:
                        target_path = p.parent
                        self.metadata[name] = meta
                        break
            except Exception:
                continue  # nosec B112

        if not target_path:
            raise PluginError(f"Plugin {name} not found")
        plugin_class = PluginLoader.load_plugin(
            target_path, trusted_root=Path(self.registry.plugin_dir)
        )
        self.plugins[name] = plugin_class

    def unload_plugin(self, name: str) -> None:
        if name in self.plugins:
            del self.plugins[name]
        self.metadata.pop(name, None)
        PluginLoader.unload_plugin_module(name)

    def reload_plugin(self, name: str) -> None:
        self.unload_plugin(name)
        self.load_plugin(name)

    def load_all(self) -> None:
        paths = self.registry.discover_plugins()
        if not paths:
            catalog_count = len(self.registry.discover_tool_catalog_manifests())
            if catalog_count:
                logger.info(
                    "Loaded 0 executable plugins (no plugin.yaml manifests under %s); "
                    "found %d separate tool.yaml catalogue entries (not loaded as ReconXPlugin).",
                    self.registry.plugin_dir,
                    catalog_count,
                )
        for p in paths:
            try:
                with open(p, encoding="utf-8") as f:
                    meta = yaml.safe_load(f)
                    name = meta.get("name")
                    if name:
                        self.load_plugin(name)
            except Exception as e:
                logger.warning("Failed to load plugin from %s: %s", p, e)

    async def execute_plugin(
        self, db: AsyncSession, name: str, target_id: str, target_val: str
    ) -> PluginResult:
        from reconx.core.scope import (
            TargetValidationError,
            is_restricted_target_address,
            normalize_target,
        )

        try:
            norm = normalize_target(target_val)
            if is_restricted_target_address(norm.value):
                return PluginResult(
                    status="error",
                    errors=[
                        f"Target '{target_val}' is restricted (loopback/internal/cloud metadata)"
                    ],
                )
        except TargetValidationError as e:
            return PluginResult(
                status="error",
                errors=[f"Invalid target '{target_val}': {e}"],
            )

        if name not in self.plugins:
            self.load_plugin(name)

        plugin_class = self.plugins[name]
        plugin_instance = plugin_class()

        # Populate instance metadata
        meta = self.metadata.get(name, {})
        plugin_instance.name = meta.get("name", "")
        plugin_instance.version = meta.get("version", "")

        sandbox = PluginSandbox(timeout=300)
        executor = PluginExecutor(db, sandbox)

        return await executor.run(plugin_instance, target_id, target_val)


plugin_manager = PluginManager()
