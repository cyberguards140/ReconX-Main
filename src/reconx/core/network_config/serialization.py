"""
ReconX Stage 23 — Universal Argument Serialization & Command Construction for Network Tools.
Transforms validated options into safe, deterministic argument arrays for subprocess execution,
enforcing positive/negative boolean semantics, secret redaction, and dry-run previews.
"""

from __future__ import annotations

import logging
import shlex
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.network_config.catalogue import (
    NetworkParameterCatalogue,
    network_parameter_catalogue,
)
from reconx.core.network_config.models import (
    BooleanToggleMode,
    NetworkParameterDefinition,
    SecurityLevel,
)

logger = logging.getLogger(__name__)


class NetworkArgumentSerializer:
    """Safely serializes validated parameters into array-based command arguments."""

    def __init__(self, catalogue: Optional[NetworkParameterCatalogue] = None) -> None:
        self.catalogue = catalogue or network_parameter_catalogue

    def serialize_command(
        self,
        tool_id: str,
        executable_path: str,
        options: Dict[str, Any],
        target: Optional[str] = None,
        redact_secrets: bool = True,
    ) -> Tuple[List[str], str]:
        """
        Construct argument array and safe string preview.
        Returns:
            (command_tokens: List[str], safe_preview: str)
        """
        tool_params = {
            p.parameter_id.split(".")[-1]: p
            for p in self.catalogue.list_parameters_for_tool(tool_id)
        }

        tokens: List[str] = [executable_path]
        positional_tokens: List[str] = []

        # Tool-specific preamble handling (e.g. OpenSSL s_client)
        if tool_id == "openssl":
            tokens.append("s_client")

        for key, val in options.items():
            clean_key = key.split(".")[-1]
            param = tool_params.get(clean_key)
            if not param:
                continue

            # Skip None or unsupplied
            if val is None:
                continue

            # Boolean Serialization
            if param.param_type == "boolean":
                bool_val = bool(val)
                arg_flag = param.short_form or param.argument or param.long_form
                if not arg_flag:
                    continue

                if param.boolean_toggle_mode == BooleanToggleMode.POSITIVE_FLAG:
                    if bool_val:
                        tokens.append(arg_flag)
                elif param.boolean_toggle_mode == BooleanToggleMode.NEGATIVE_FLAG:
                    # If default is False (e.g. no_ping=False), setting it to True activates the negative flag (e.g. -Pn)
                    # If default is True, setting it to False activates the negative flag
                    if param.default is False and bool_val:
                        tokens.append(arg_flag)
                    elif param.default is True and not bool_val:
                        tokens.append(arg_flag)
                    elif bool_val:
                        tokens.append(arg_flag)
                elif param.boolean_toggle_mode == BooleanToggleMode.INVERSE_FLAG:
                    if not bool_val:
                        tokens.append(arg_flag)
                elif param.boolean_toggle_mode == BooleanToggleMode.EXPLICIT_VALUE:
                    tokens.append(f"{arg_flag}={str(bool_val).lower()}")
                continue

            # Positional parameter
            if param.serialization == "POSITIONAL":
                positional_tokens.append(str(val))
                continue

            flag = param.short_form or param.argument or param.long_form
            if not flag:
                continue

            # List serialization
            if isinstance(val, list):
                if param.repeatability == "repeatable":
                    for item in val:
                        tokens.extend([flag, str(item)])
                else:
                    # Comma-separated list
                    csv_str = ",".join(str(x) for x in val)
                    tokens.extend([flag, csv_str])
                continue

            # Concat mode e.g. -T4
            if param.serialization == "FLAG_VALUE_CONCAT":
                tokens.append(f"{flag}{val}")
            # Equal mode e.g. --top-ports=100
            elif param.serialization == "FLAG_VALUE_EQUAL":
                tokens.append(f"{flag}={val}")
            # Default space mode e.g. -p 80,443
            else:
                tokens.extend([flag, str(val)])

        # Append positional arguments
        if positional_tokens:
            tokens.extend(positional_tokens)
        elif target:
            # If target was passed explicitly and not yet in positional
            tokens.append(target.strip())

        # Build safe command preview
        preview_tokens = []
        for t in tokens:
            if redact_secrets and any(s in t.lower() for s in ("token=", "key=", "secret=", "password=")):
                preview_tokens.append("[REDACTED]")
            else:
                preview_tokens.append(shlex.quote(t))

        safe_preview = " ".join(preview_tokens)
        return tokens, safe_preview


# Global singleton instance
network_argument_serializer = NetworkArgumentSerializer()
