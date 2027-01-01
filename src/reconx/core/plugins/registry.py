from pathlib import Path


class PluginRegistry:
    def __init__(self, plugin_dir: str = "src/reconx/plugins"):
        self.plugin_dir = Path(plugin_dir)

    def discover_plugins(self) -> list[Path]:
        """Discover executable ReconX plugin manifests (plugin.yaml)."""
        if not self.plugin_dir.exists():
            return []
        return list(self.plugin_dir.rglob("plugin.yaml"))

    def discover_tool_catalog_manifests(self) -> list[Path]:
        """Discover separate bundled tool-catalogue entries (tool.yaml), distinct from plugin.yaml plugins."""
        if not self.plugin_dir.exists():
            return []
        return list(self.plugin_dir.rglob("tool.yaml"))
