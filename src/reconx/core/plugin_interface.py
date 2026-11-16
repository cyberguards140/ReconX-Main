"""Standard PluginInterface definition for ReconX plugins."""

from abc import ABC, abstractmethod
from typing import Any


class PluginInterface(ABC):
    """Base interface required for all modular tool adapters and plugins."""

    @abstractmethod
    async def execute(self, config: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        """Execute the plugin against the target specified in the context."""
        pass
