from reconx.core.tools.base import BaseToolAdapter, ToolMetadata


def __getattr__(name: str):
    if name == "tool_registry":
        from reconx.core.tools.registry import tool_registry
        return tool_registry
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["BaseToolAdapter", "ToolMetadata", "tool_registry"]
