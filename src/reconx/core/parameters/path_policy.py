"""Safe filesystem path policy for tool input/output parameters (EXT-008).

Anchors all tool output paths strictly within ReconX project directories
(`outputs/`, `reports/`, `data/`, or explicit `RECONX_OUTPUT_DIR`) and
prevents traversal and symlink escapes without creating directories during
validation.
"""

from __future__ import annotations

import os
from pathlib import Path

from reconx.core.paths import BASE_DIR, OUTPUTS_DIR, REPORTS_DIR

_SENSITIVE_INPUT_PREFIXES = (
    "/proc",
    "/sys",
    "/dev",
    "/etc/shadow",
    "/etc/gshadow",
    "/etc/passwd",
    "/etc/sudoers",
    "/etc/ssh",
    "/etc/master.passwd",
)

_OUTPUT_PARAM_NAMES = {
    "output_file",
    "output_xml",
    "output_normal",
    "output_json",
    "output_dir",
    "output_path",
    "report_path",
}


def get_allowed_output_roots() -> list[Path]:
    """Return canonical allowed root directories for tool-written output files."""
    override = os.environ.get("RECONX_OUTPUT_DIR", "").strip()
    if override:
        return [Path(os.path.realpath(os.path.expanduser(override)))]
    return [
        Path(os.path.realpath(OUTPUTS_DIR)),
        Path(os.path.realpath(REPORTS_DIR)),
        Path(os.path.realpath(BASE_DIR / "data")),
    ]


def is_output_path_param(param_id: str) -> bool:
    """Return True when parameter represents a tool-written output path."""
    clean = param_id.split(".")[-1].lower()
    return clean in _OUTPUT_PARAM_NAMES or clean.startswith("output_")


def _is_within_root(candidate: Path, root: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def validate_output_path(
    raw_path: str,
    *,
    expect_directory: bool = False,
) -> tuple[str | None, str | None]:
    """Validate and normalize a tool output path against allowed ReconX roots.

    Returns (normalized_absolute_path, error_message).
    """
    if not isinstance(raw_path, str):
        return None, f"Expected string path, got '{type(raw_path).__name__}'"
    s_val = raw_path.strip()
    if not s_val:
        return None, "Output path cannot be empty"
    if any(ch in s_val for ch in ("\x00", "\n", "\r")):
        return None, "Output path contains illegal control or null characters"

    roots = get_allowed_output_roots()
    raw_p = Path(os.path.expanduser(s_val))
    candidate = raw_p if raw_p.is_absolute() else (roots[0] / raw_p)

    # Resolve symlinks on existing ancestors as well as the leaf path
    resolved = Path(os.path.realpath(candidate))
    if not any(_is_within_root(resolved, root) for root in roots):
        allowed_str = ", ".join(str(r) for r in roots)
        return (
            None,
            f"Output path '{s_val}' resolves to '{resolved}' outside allowed ReconX output directories ({allowed_str})",
        )

    if resolved.exists():
        if expect_directory and not resolved.is_dir():
            return None, f"Output directory path '{s_val}' already exists as a regular file"
        if not expect_directory and resolved.is_dir():
            return None, f"Output file path '{s_val}' refers to an existing directory"
        if not os.access(resolved, os.W_OK):
            return None, f"Output path '{s_val}' is not writable"
    else:
        # Check nearest existing ancestor is writable
        ancestor = resolved.parent
        while ancestor != ancestor.parent and not ancestor.exists():
            ancestor = ancestor.parent
        if ancestor.exists() and not os.access(ancestor, os.W_OK):
            return None, f"Parent directory '{ancestor}' for output path '{s_val}' is not writable"

    return str(resolved), None


def validate_input_path(raw_path: str) -> tuple[str | None, str | None]:
    """Validate an operator-supplied input file/directory path without breaking system wordlists."""
    if not isinstance(raw_path, str):
        return None, f"Expected string path, got '{type(raw_path).__name__}'"
    s_val = raw_path.strip()
    if not s_val:
        return None, "Path cannot be empty"
    if any(ch in s_val for ch in ("\x00", "\n", "\r")):
        return None, "Path contains illegal control or null characters"

    resolved_str = os.path.realpath(os.path.expanduser(s_val))
    for prefix in _SENSITIVE_INPUT_PREFIXES:
        if resolved_str == prefix or resolved_str.startswith(prefix + "/"):
            return None, f"Input path '{s_val}' references restricted system location '{prefix}'"
    if "/.ssh/" in resolved_str or resolved_str.endswith("/.ssh"):
        return None, f"Input path '{s_val}' references restricted SSH credential directory"

    return s_val, None
