"""
Universal Tool Adapter Contract and Base Implementation for ReconX Stage 6.
Provides the 8 standardized operations while preserving 100% backward compatibility
with BaseToolAdapter and the existing plugin system.
"""

from abc import ABC, abstractmethod
import asyncio
import logging
from pathlib import Path
import re
from typing import Any, Callable

from reconx.core.execution.lifecycle import ExecutionContext
from reconx.core.execution.normalizer import ResultNormalizer
from reconx.core.execution.parser import UniversalOutputParser
from reconx.core.execution.process import UniversalProcessManager
from reconx.core.jobs.process_manager import ProcessResult
from reconx.core.parameters.builder import UniversalArgumentBuilder
from reconx.core.parameters.registry import parameter_registry
from reconx.core.parameters.validator import ParameterValidator
from reconx.core.tools.base import BaseToolAdapter, ToolMetadata

logger = logging.getLogger("reconx.core.execution.adapter")


def _validate_clean_target(target: str) -> str:
    """Validate target string to eliminate command-injection risks."""
    if not target or not isinstance(target, str):
        raise ValueError("Target must be a non-empty string")
    stripped = target.strip()
    if stripped.startswith("-"):
        raise ValueError(f"Target cannot start with a hyphen: {stripped}")
    if any(c in stripped for c in (";", "&", "|", "`", "$", "\n", "\r", "\x00", "'", '"', "<", ">")):
        raise ValueError(f"Target contains illegal command characters: {stripped}")
    return stripped


class UniversalToolAdapter(ABC):
    """Authoritative abstract interface for all external tool adapters in Stage 6."""

    @abstractmethod
    def validate(self, target: str, options: dict[str, Any] | None = None) -> tuple[bool, str | None]:
        """Validate target and parameter options against security constraints and parameter schema."""
        pass

    @abstractmethod
    def build_arguments(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        """Construct safe token array without shell concatenation."""
        pass

    @abstractmethod
    def prepare(self, context: ExecutionContext) -> None:
        """Prepare environment, workspace directories, or transient files prior to process launch."""
        pass

    @abstractmethod
    async def execute(self, context: ExecutionContext) -> ProcessResult:
        """Execute tool asynchronously within isolated execution context and tree-aware process groups."""
        pass

    @abstractmethod
    def parse_output(self, raw_output: str, exit_code: int = 0) -> list[dict[str, Any]] | list[str]:
        """Parse raw process output into structured dictionary records or lines."""
        pass

    @abstractmethod
    def normalize(
        self,
        raw_output: str,
        target: str,
        exit_code: int = 0,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize raw output into standard (assets, findings) tuple."""
        pass

    @abstractmethod
    def health_check(self) -> dict[str, Any]:
        """Report executable installation, version detection, and operational readiness."""
        pass

    @abstractmethod
    def get_metadata(self) -> ToolMetadata:
        """Retrieve tool metadata specification."""
        pass


class BaseUniversalAdapter(BaseToolAdapter, UniversalToolAdapter):
    """
    Standard base class for universal adapters.
    Bridges BaseToolAdapter and UniversalToolAdapter.
    """

    def __init__(self, metadata: ToolMetadata):
        super().__init__(metadata)

    def validate(self, target: str, options: dict[str, Any] | None = None) -> tuple[bool, str | None]:
        """Default validation: target syntax and strict schema validation."""
        try:
            _validate_clean_target(target)
        except ValueError as e:
            return False, str(e)

        opts = options or {}
        schema = parameter_registry.get_schema(self.id)
        if schema:
            saved = parameter_registry.get_saved_config(self.id)
            valid_saved = {
                k.split(".")[-1]: v for k, v in saved.items() if k.split(".")[-1] in schema.parameters
            }
            val_res = ParameterValidator.validate(
                schema,
                opts,
                target=target,
                strict=True,
                saved_options=valid_saved,
            )
            if not val_res.is_valid:
                return False, "; ".join(val_res.errors)

        return True, None

    def build_arguments(self, target: str, options: dict[str, Any] | None = None) -> list[str]:
        """Build validated arguments through parameter_registry (applying saved config) without silent fallback."""
        opts = options or {}
        if getattr(self, "is_retired", False):
            raise ValueError(
                f"Tool '{self.id}' is retired and prohibited in ReconX pure reconnaissance mode"
            )
        schema = parameter_registry.get_schema(self.id)
        if schema:
            built = parameter_registry.build_arguments(
                self.id,
                options=opts,
                target=target,
                executable_binary=getattr(self.metadata, "binary", None) or self.id,
                strict=True,
            )
            return built.command_args

        return self.build_command(target, opts)

    def prepare(self, context: ExecutionContext) -> None:
        """Prepare execution workspace if needed."""
        if context.workspace_dir and not context.workspace_dir.exists():
            context.workspace_dir.mkdir(parents=True, exist_ok=True)

    async def execute(self, context: ExecutionContext) -> ProcessResult:
        """Execute process with UniversalProcessManager using token array and process isolation."""
        if getattr(self, "is_retired", False):
            raise ValueError(
                f"Tool '{self.id}' is retired and prohibited in ReconX pure reconnaissance mode"
            )
        self.refresh_installation_status()

        if not self.metadata.installed:
            return await self.fallback_execution(
                target=context.target,
                options=context.options,
                timeout=context.timeout,
                on_stdout=context.on_stdout,
                on_stderr=context.on_stderr,
            )

        cmd = self.build_arguments(context.target, context.options)
        return await UniversalProcessManager.execute_process(
            command=cmd,
            context=context,
            cwd=context.workspace_dir,
            timeout=context.timeout,
            on_stdout=context.on_stdout,
            on_stderr=context.on_stderr,
        )

    def parse_output(self, raw_output: str, exit_code: int = 0) -> list[dict[str, Any]] | list[str]:
        """Resilient auto-parsing."""
        return UniversalOutputParser.auto_parse(raw_output)

    def normalize(
        self,
        raw_output: str,
        target: str,
        exit_code: int = 0,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Normalize using ResultNormalizer."""
        return ResultNormalizer.normalize(self.id, raw_output, target, exit_code)

    def health_check(self) -> dict[str, Any]:
        """Health and readiness status."""
        installed, path, ver = self.refresh_installation_status()
        return {
            "tool_id": self.id,
            "installed": installed,
            "executable_path": path,
            "version": ver,
            "risk_level": self.metadata.risk_level,
            "category": self.metadata.category,
        }

    def get_metadata(self) -> ToolMetadata:
        return self.metadata

    # --- Backward Compatibility Overrides ---

    def normalize_assets(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        assets, _ = self.normalize(raw_output, target)
        return assets

    def normalize_findings(self, raw_output: str, target: str) -> list[dict[str, Any]]:
        _, findings = self.normalize(raw_output, target)
        return findings

    async def run(
        self,
        target: str,
        options: dict[str, Any] | None = None,
        timeout: float | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ProcessResult:
        """Run wrapper converting parameters to an ExecutionContext."""
        import uuid
        exec_id = f"exec_{uuid.uuid4().hex[:12]}"
        ctx = ExecutionContext(
            execution_id=exec_id,
            tool_id=self.id,
            target=target,
            options=options or {},
            timeout=timeout or self.default_timeout,
            on_stdout=on_stdout,
            on_stderr=on_stderr,
        )
        return await self.execute(ctx)
