"""
Authoritative tool definitions, status enumerations, and metadata schemas for ReconX.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class InstallationStatus(str, Enum):
    INSTALLED = "installed"
    MISSING = "missing"
    INACCESSIBLE = "inaccessible"


class VersionStatus(str, Enum):
    COMPATIBLE = "compatible"
    COMPATIBLE_WITH_WARNING = "compatible_with_warning"
    OUTDATED = "outdated"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"
    MISSING = "missing"
    FAILED = "failed"


class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class IntegrationStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    ADAPTER_MISSING = "adapter_missing"
    UNVERIFIED = "unverified"


class ParameterCoverageStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"


class DashboardIntegrationStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    MISSING = "missing"


class ExecutionReadinessStatus(str, Enum):
    READY = "ready"
    BLOCKED = "blocked"
    REQUIRES_CONFIGURATION = "requires_configuration"


class ExecutableConfig(BaseModel):
    name: str
    detection_strategy: str = "path_lookup"
    custom_path: str | None = None
    search_paths: list[str] = Field(
        default_factory=lambda: [
            "~/.local/bin",
            "~/go/bin",
            "/usr/local/bin",
            "/usr/bin",
            "/bin",
        ]
    )


class VersionConfig(BaseModel):
    detection_command: list[str] = Field(default_factory=lambda: ["--version"])
    regex_pattern: str = r"(\d+(?:\.\d+)+)"
    min_version: str | None = None
    max_version: str | None = None
    timeout_seconds: float = 2.0


class HealthCheckResult(BaseModel):
    check_name: str
    passed: bool
    status: str  # "pass", "warn", "fail"
    message: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class ToolHealthReport(BaseModel):
    tool_id: str
    overall_health: HealthStatus
    execution_readiness: ExecutionReadinessStatus
    installation_status: InstallationStatus
    version_status: VersionStatus
    resolved_path: str | None = None
    detected_version: str | None = None
    last_checked: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    checks: list[HealthCheckResult] = Field(default_factory=list)


class ParameterRegistryReference(BaseModel):
    registry_id: str
    version: str = "3.0.0"
    total_parameters: int = 0
    required_parameters: list[str] = Field(default_factory=list)
    optional_parameters: list[str] = Field(default_factory=list)
    supported_flags: list[str] = Field(default_factory=list)
    prohibited_flags: list[str] = Field(default_factory=list)


class ToolDefinition(BaseModel):
    id: str
    name: str
    category: str
    description: str
    license: str
    documentation_url: str
    executable: ExecutableConfig
    version_config: VersionConfig
    capabilities: list[str] = Field(default_factory=list)
    output_formats: list[str] = Field(default_factory=lambda: ["json"])
    supported_platforms: list[str] = Field(
        default_factory=lambda: ["linux", "darwin", "windows"]
    )
    adapter_class: str | None = None
    integration_level: str = "level_5_adapter"
    parameter_ref: ParameterRegistryReference
    risk_level: str = "safe"
    default_timeout: int = 300
    supports_streaming: bool = True
    supports_cancellation: bool = True
