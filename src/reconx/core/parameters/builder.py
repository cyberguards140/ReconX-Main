"""
Universal Argument Construction Engine for ReconX V3.0.0.
Stage 5: Transforms validated parameter models into executable argument arrays.
Guarantees pure array execution, exact flag spelling, secret redaction, and zero shell injection.
"""

import logging
import shlex
from typing import Any
from pydantic import BaseModel, Field

from reconx.core.parameters.definitions import (
    ParameterDefinition,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.parameters.validator import ParameterValidator, ValidationResult

logger = logging.getLogger("reconx.core.parameters.builder")


class ParameterValidationError(Exception):
    """Raised when parameter validation fails during argument construction."""

    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


class BuiltCommand(BaseModel):
    tool_id: str
    target: str | None = None
    command_args: list[str] = Field(default_factory=list)
    safe_preview: str = ""
    redacted_preview: str = ""
    applied_options: dict[str, Any] = Field(default_factory=dict)
    validation_result: ValidationResult

    def __iter__(self):
        return iter(self.command_args)

    def __getitem__(self, idx):
        return self.command_args[idx]

    def __len__(self):
        return len(self.command_args)

    def __contains__(self, item):
        return item in self.command_args


class UniversalArgumentBuilder:
    """Constructs safe, validated command-line argument arrays for external tools."""

    @classmethod
    def build(
        cls,
        *args,
        tool_id: str | None = None,
        schema: ToolParameterSchema | None = None,
        options: dict[str, Any] | None = None,
        target: str | None = None,
        executable_binary: str | None = None,
        mask_secrets: bool = False,
        strict: bool = True,
        saved_options: dict[str, Any] | None = None,
        workflow_options: dict[str, Any] | None = None,
        **kwargs,
    ) -> BuiltCommand:
        from reconx.core.parameters.registry import parameter_registry

        # Parse positional args if provided
        for arg in args:
            if isinstance(arg, ToolParameterSchema):
                schema = arg
                tool_id = schema.tool_id
            elif isinstance(arg, dict) and options is None:
                options = arg
            elif isinstance(arg, str):
                if tool_id is None and parameter_registry.get_schema(arg):
                    tool_id = arg
                elif target is None:
                    target = arg
                elif tool_id is None:
                    tool_id = arg

        if schema is None and tool_id:
            schema = parameter_registry.get_schema(tool_id)

        if schema is None:
            raise ValueError(f"No schema provided or found for tool '{tool_id}'")

        if tool_id is None:
            tool_id = schema.tool_id

        opts = options or {}

        # 1. Validate Parameters (strict=True rejects unknown/invalid/unsupported params explicitly)
        val_result = ParameterValidator.validate(
            schema,
            opts,
            target=target,
            strict=strict,
            saved_options=saved_options,
            workflow_options=workflow_options,
        )
        if not val_result.is_valid:
            raise ParameterValidationError(val_result.errors)

        sanitized = val_result.sanitized_options

        # 2. Base Command
        bin_name = executable_binary or schema.tool_id
        cmd_args: list[str] = [bin_name]
        redacted_args: list[str] = [bin_name]
        positional_args: list[tuple[int, str, str]] = []  # (priority, value, redacted_val)

        # 3. Handle Target if supplied separately
        clean_target = target.strip() if target else None

        # 4. Process Each Parameter
        for param_id, param_def in schema.parameters.items():
            if not param_def.is_supported:
                continue

            val = sanitized.get(param_id)
            if val is None:
                continue

            # Check if this parameter is the target parameter and target was passed explicitly
            if clean_target and param_id in ("domain", "url", "target"):
                val = clean_target

            # Skip inactive booleans for SWITCH serialization
            if param_def.param_type == ParameterType.BOOLEAN and not val and param_def.serialization == ParameterSerialization.BOOLEAN_SWITCH:
                continue

            flag = param_def.long_flag or param_def.short_flag or ""

            # Positional Argument
            if param_def.serialization == ParameterSerialization.POSITIONAL:
                if str(val).strip():
                    pos = param_def.position if param_def.position is not None else 100
                    positional_args.append((pos, str(val).strip(), str(val).strip()))
                continue

            # Boolean Switch (Flag only when True)
            if param_def.serialization == ParameterSerialization.BOOLEAN_SWITCH:
                if val is True and flag:
                    cmd_args.append(flag)
                    redacted_args.append(flag)
                continue

            # Inverse Boolean Switch (Flag only when False)
            if param_def.serialization == ParameterSerialization.INVERSE_BOOLEAN_SWITCH:
                if val is False and flag:
                    cmd_args.append(flag)
                    redacted_args.append(flag)
                continue

            # Boolean with Explicit Value (e.g. --flag=true or --flag true)
            if param_def.serialization == ParameterSerialization.BOOLEAN_EXPLICIT_VALUE:
                b_str = "true" if val else "false"
                cmd_args.extend([flag, b_str])
                redacted_args.extend([flag, b_str])
                continue

            # Flag + Value Separated by Space
            if param_def.serialization == ParameterSerialization.FLAG_VALUE_SPACE:
                s_val = str(val).strip()
                if s_val:
                    if flag:
                        cmd_args.extend([flag, s_val])
                        r_val = "***REDACTED***" if param_def.is_secret else s_val
                        redacted_args.extend([flag, r_val])
                    else:
                        cmd_args.append(s_val)
                        redacted_args.append(s_val)
                continue

            # Flag + Value Separated by Equals (--flag=val)
            if param_def.serialization == ParameterSerialization.FLAG_VALUE_EQUALS:
                s_val = str(val).strip()
                if s_val:
                    cmd_args.append(f"{flag}={s_val}")
                    r_val = "***REDACTED***" if param_def.is_secret else s_val
                    redacted_args.append(f"{flag}={r_val}")
                continue

            # Attached Flag (e.g. -T4 or -p80)
            if param_def.serialization == ParameterSerialization.FLAG_VALUE_ATTACHED:
                s_val = str(val).strip()
                if s_val:
                    # If flag is like -T and val is 4, produces -T4
                    combined = f"{flag}{s_val}" if not s_val.startswith(flag) else s_val
                    cmd_args.append(combined)
                    redacted_args.append(combined)
                continue

            # Comma Separated (e.g. -mc 200,301)
            if param_def.serialization == ParameterSerialization.COMMA_SEPARATED:
                if isinstance(val, list):
                    joined = ",".join(str(x).strip() for x in val if str(x).strip())
                else:
                    joined = str(val).strip()
                if joined:
                    cmd_args.extend([flag, joined])
                    redacted_args.extend([flag, joined])
                continue

            # Repeated Flag (e.g. -H "H1" -H "H2")
            if param_def.serialization == ParameterSerialization.REPEATED_FLAG:
                items = val if isinstance(val, list) else [val]
                for item in items:
                    s_item = str(item).strip()
                    if s_item:
                        cmd_args.extend([flag, s_item])
                        r_item = "***REDACTED***" if param_def.is_secret else s_item
                        redacted_args.extend([flag, r_item])
                continue

        # 5. Append Positional Arguments in Priority Order
        positional_args.sort(key=lambda x: x[0])
        for _, p_val, r_val in positional_args:
            cmd_args.append(p_val)
            redacted_args.append(r_val)

        # 6. Fallback target appending if not yet consumed
        if clean_target and clean_target not in cmd_args:
            # Check if target flag is needed by tool
            if schema.tool_id in ("subfinder", "dnsx") and "-d" not in cmd_args and "-dL" not in cmd_args and "-l" not in cmd_args:
                cmd_args.extend(["-d", clean_target])
                redacted_args.extend(["-d", clean_target])
            elif schema.tool_id == "httpx" and "-u" not in cmd_args and "-l" not in cmd_args:
                cmd_args.extend(["-u", clean_target])
                redacted_args.extend(["-u", clean_target])
            elif schema.tool_id == "gobuster" and "-u" not in cmd_args and "--url" not in cmd_args:
                cmd_args.extend(["-u", clean_target])
                redacted_args.extend(["-u", clean_target])
            elif schema.tool_id == "katana" and "-u" not in cmd_args and "-list" not in cmd_args:
                cmd_args.extend(["-u", clean_target])
                redacted_args.extend(["-u", clean_target])
            elif schema.tool_id == "ffuf" and "-u" not in cmd_args:
                url_val = clean_target if "FUZZ" in clean_target else f"https://{clean_target}/FUZZ"
                cmd_args.extend(["-u", url_val])
                redacted_args.extend(["-u", url_val])
            elif schema.tool_id == "naabu" and "-host" not in cmd_args and "-list" not in cmd_args and "-l" not in cmd_args:
                cmd_args.extend(["-host", clean_target])
                redacted_args.extend(["-host", clean_target])
            elif schema.tool_id in ("nmap", "gau") and clean_target not in cmd_args:
                cmd_args.append(clean_target)
                redacted_args.append(clean_target)

        safe_preview = " ".join(shlex.quote(arg) for arg in cmd_args)
        redacted_preview = " ".join(shlex.quote(arg) for arg in redacted_args)

        return BuiltCommand(
            tool_id=schema.tool_id,
            target=clean_target,
            command_args=redacted_args if mask_secrets else cmd_args,
            safe_preview=safe_preview,
            redacted_preview=redacted_preview,
            applied_options=sanitized,
            validation_result=val_result,
        )
