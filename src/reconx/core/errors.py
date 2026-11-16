"""Compatibility re-export of ReconX core exception classes."""

from reconx.core.exceptions.errors import (
    ConfigurationError,
    DnsError,
    HttpError,
    PluginError,
    ReconXError,
    ReportError,
    ValidationError,
    WorkflowError,
)

__all__ = [
    "ReconXError",
    "ValidationError",
    "PluginError",
    "WorkflowError",
    "DnsError",
    "HttpError",
    "ConfigurationError",
    "ReportError",
]
