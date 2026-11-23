"""
Structured version detection and SemVer compatibility evaluation for ReconX tools.
"""

import logging
import re
import subprocess  # nosec B404
from typing import Any

from reconx.core.tools.definitions import VersionConfig, VersionStatus

logger = logging.getLogger("reconx.core.tools.versioning")

_VERSION_CACHE: dict[str, tuple[str | None, VersionStatus, str]] = {}


class VersionDetectionService:
    """Detects and validates external tool versions safely with timeout protection."""

    @staticmethod
    def _parse_version_tuple(v_str: str | None) -> tuple[int, ...]:
        """Convert a version string into an integer tuple for comparison."""
        if not v_str:
            return (0, 0, 0)
        cleaned = re.sub(r"^[^\d]*", "", v_str.strip())
        digits = []
        for part in cleaned.split("."):
            m = re.match(r"^(\d+)", part)
            if m:
                digits.append(int(m.group(1)))
            else:
                break
        return tuple(digits) if digits else (0, 0, 0)

    @classmethod
    def clean_extracted_version(cls, raw_output: str, regex_pattern: str) -> str | None:
        """Extract sanitized version string from raw stdout/stderr."""
        if not raw_output:
            return None
        # Try specific regex first
        m = re.search(regex_pattern, raw_output)
        if m:
            return m.group(1).strip()
        # Fallback to general SemVer regex
        m_fallback = re.search(r"(\d+\.\d+(?:\.\d+)?)", raw_output)
        if m_fallback:
            return m_fallback.group(1).strip()
        return None

    @classmethod
    def compare_compatibility(
        cls,
        detected_version: str | None,
        min_version: str | None = None,
        max_version: str | None = None,
    ) -> tuple[VersionStatus, str]:
        """Evaluate whether a detected version satisfies compatibility constraints."""
        if not detected_version or detected_version == "unknown":
            return (
                VersionStatus.UNKNOWN,
                "Version string could not be extracted; running in unverified compatibility mode",
            )

        det_tuple = cls._parse_version_tuple(detected_version)

        if min_version:
            min_tuple = cls._parse_version_tuple(min_version)
            if det_tuple < min_tuple:
                return (
                    VersionStatus.OUTDATED,
                    f"Detected version {detected_version} is below minimum certified version {min_version}",
                )

        if max_version:
            max_tuple = cls._parse_version_tuple(max_version)
            if det_tuple > max_tuple:
                return (
                    VersionStatus.COMPATIBLE_WITH_WARNING,
                    f"Detected version {detected_version} is higher than maximum tested version {max_version}",
                )

        return (
            VersionStatus.COMPATIBLE,
            f"Version {detected_version} is fully compatible and certified",
        )

    @classmethod
    def detect(
        cls,
        executable_path: str,
        config: VersionConfig | None = None,
        use_cache: bool = True,
    ) -> tuple[VersionStatus, str | None, str]:
        """Execute version detection command with strict timeout.

        Returns:
            (VersionStatus, detected_version_string, diagnostic_details)
        """
        cfg = config or VersionConfig()

        if use_cache and executable_path in _VERSION_CACHE:
            return _VERSION_CACHE[executable_path]

        cmd = [executable_path] + cfg.detection_command

        try:
            res = subprocess.run(  # nosec B603
                cmd,
                capture_output=True,
                text=True,
                timeout=cfg.timeout_seconds,
            )
            raw = (res.stdout or "") + " " + (res.stderr or "")
            ver_str = cls.clean_extracted_version(raw, cfg.regex_pattern)

            if ver_str:
                status, msg = cls.compare_compatibility(
                    ver_str, cfg.min_version, cfg.max_version
                )
                result = (status, ver_str, msg)
            else:
                result = (
                    VersionStatus.UNKNOWN,
                    None,
                    f"Command succeeded (code {res.returncode}) but no version matched pattern: {raw.strip()[:100]}",
                )

            _VERSION_CACHE[executable_path] = result
            return result

        except subprocess.TimeoutExpired:
            return (
                VersionStatus.FAILED,
                None,
                f"Version detection timed out after {cfg.timeout_seconds}s for '{executable_path}'",
            )
        except PermissionError:
            return (
                VersionStatus.FAILED,
                None,
                f"Permission denied executing '{executable_path}' for version detection",
            )
        except Exception as e:
            logger.debug(f"Version detection error on {executable_path}: {e}")
            return (
                VersionStatus.FAILED,
                None,
                f"Version detection encountered error: {str(e)}",
            )

    @classmethod
    def clear_cache(cls):
        """Reset the internal version detection cache."""
        _VERSION_CACHE.clear()
