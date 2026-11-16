from datetime import datetime, timezone
from typing import Any


class PluginRegistry:
    """Registry for discovering and tracking installed plugins."""

    def __init__(self) -> None:
        self.plugins: dict[str, dict[str, Any]] = {}

    def search(self, query: str) -> list[str]:
        return [p for p in self.plugins if query.lower() in p.lower()]

    def install(self, name: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        plugin_info = {
            "name": name,
            "installed": True,
            "installed_at": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {},
        }
        self.plugins[name] = plugin_info
        return plugin_info

    def get(self, name: str) -> dict[str, Any] | None:
        return self.plugins.get(name)

    def uninstall(self, name: str) -> bool:
        if name in self.plugins:
            del self.plugins[name]
            return True
        return False
