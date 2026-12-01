"""
ReconX Stage 41 — Non-Fabricating Version Normalization, Branch Matching & Scheme-Aware Comparison Engine.

Handles SemVer, major.minor partials (strictly WITHOUT fabricating `.0`), major-only,
CalVer/date versions, OpenSSH p-releases, distro packages, pre-release channels, build IDs,
version ranges, and unparseable values while keeping the exact raw observation.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from reconx.core.tech_lifecycle.models import (
    LifecyclePolicyBranch,
    LifecycleStatus,
    NormalizedVersionDetail,
    ReleaseChannel,
    VersionComparisonOutcome,
    VersionFormat,
    VersionIdentificationConfidence,
)
from reconx.core.versions.normalizer import VersionNormalizer


_UNKNOWN_MARKERS = {"", "unknown", "n/a", "na", "none", "null", "masked", "latest", "stable"}
_RANGE_RE = re.compile(r"(?:>=|<=|!=|>|<|\^|~|\*|\.x\b|\d\s+-\s*\d)", re.IGNORECASE)
_CALVER_RE = re.compile(r"^v?((?:19|20)\d{2})[-./](\d{1,2})(?:[-./](\d{1,2}))?(?:[-.+](\d+))?$", re.IGNORECASE)
_COMPACT_DATE_RE = re.compile(r"^((?:19|20)\d{2})(0[1-9]|1[0-2])([0-2]\d|3[01])$")
_SEMVER_OR_PARTIAL_RE = re.compile(
    r"^(?P<major>\d+)(?:\.(?P<minor>\d+)(?:\.(?P<patch>\d+))?)?(?:\.(?P<rev>\d+))?",
)
_OPENSSH_RE = re.compile(r"^(?P<major>\d+)\.(?P<minor>\d+)(?P<p>p\d+)", re.IGNORECASE)
_CHANNEL_MAP = {
    "lts": ReleaseChannel.LTS,
    "rc": ReleaseChannel.RC,
    "beta": ReleaseChannel.BETA,
    "alpha": ReleaseChannel.ALPHA,
    "preview": ReleaseChannel.PREVIEW,
    "nightly": ReleaseChannel.NIGHTLY,
    "dev": ReleaseChannel.NIGHTLY,
    "canary": ReleaseChannel.NIGHTLY,
    "maint": ReleaseChannel.MAINTENANCE,
}


class LifecycleVersionEngine:
    """Reusable strict version normalizer and scheme-aware comparator for Stage 41."""

    @classmethod
    def parse_version(
        cls,
        raw_version: Optional[str],
        *,
        product_hint: Optional[str] = None,
        version_scheme_hint: Optional[str] = None,
        source_confidence_kind: Optional[str] = None,
    ) -> NormalizedVersionDetail:
        if raw_version is None:
            return NormalizedVersionDetail(
                original_version=None,
                normalized_version=None,
                release_channel=ReleaseChannel.UNKNOWN,
                version_format=VersionFormat.UNKNOWN_UNPARSEABLE,
                parsing_result="missing",
                parsing_confidence=0.0,
                version_id_confidence=VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN,
                normalization_method="none",
            )

        orig = str(raw_version)
        clean = orig.strip()
        if clean.lower() in _UNKNOWN_MARKERS:
            return NormalizedVersionDetail(
                original_version=orig,
                normalized_version=None,
                release_channel=ReleaseChannel.STABLE if clean.lower() == "stable" else ReleaseChannel.UNKNOWN,
                version_format=VersionFormat.UNKNOWN_UNPARSEABLE,
                parsing_result="missing",
                parsing_confidence=0.0,
                version_id_confidence=VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN,
                normalization_method="unknown_marker",
            )

        # Strip common product prefixes (e.g. "nginx/1.24.0", "ver 2.1", "v18.2.0")
        work = re.sub(r"^(?:[A-Za-z][A-Za-z0-9._-]*/\s*|version\s*[:\-_]?\s*|ver\s*[:\-_]?\s*|v(?=\d))", "", clean, flags=re.IGNORECASE).strip()

        # 1. Explicit version range detection (e.g. ">=18.0 <19.0", "1.20.x", "^18.2.0")
        if _RANGE_RE.search(work):
            maj_m = re.search(r"(\d+)(?:\.(\d+))?", work)
            maj = int(maj_m.group(1)) if maj_m else None
            min_v = int(maj_m.group(2)) if (maj_m and maj_m.group(2) is not None) else None
            return NormalizedVersionDetail(
                original_version=orig,
                normalized_version=work,
                major=maj,
                minor=min_v,
                patch=None,
                range_expression=work,
                release_channel=ReleaseChannel.UNKNOWN,
                version_format=VersionFormat.VERSION_RANGE,
                parsing_result="parsed_range",
                parsing_confidence=0.60,
                version_id_confidence=VersionIdentificationConfidence.VERSION_RANGE,
                normalization_method="range_parser",
            )

        # 2. Extract distro suffix & build metadata before numeric splitting
        stage20_norm = VersionNormalizer.normalize_version(work, product_hint=product_hint)
        distro_suffix = stage20_norm.distribution_suffix
        build_id = stage20_norm.build
        if not build_id:
            b_match = re.search(r"\+([A-Za-z0-9_.\-]+)", work)
            if b_match:
                build_id = b_match.group(1)

        # Strip distro suffix in parentheses or after whitespace for pure numeric parse
        core = work
        if distro_suffix:
            idx = core.lower().find(distro_suffix.lower())
            if idx > 0:
                core = re.sub(r"[\s(\[]+$", "", core[:idx]).strip()
        if build_id and f"+{build_id}" in core:
            core = core.split(f"+{build_id}", 1)[0].strip()

        # Detect release channel from tokens
        channel = ReleaseChannel.STABLE
        core_l = core.lower()
        for tok, ch in _CHANNEL_MAP.items():
            if re.search(rf"(?:^|[-_.+]){tok}\d*(?:$|[-_.+])", core_l):
                channel = ch
                break

        # Strip trailing pre-release tag for numeric extraction cleanly
        core_num = re.split(r"[-_](?:rc|beta|alpha|preview|nightly|dev|canary|lts)", core, maxsplit=1, flags=re.IGNORECASE)[0].strip()

        # 3. CalVer / Date-based version check (e.g. 2024.04, 2026-01-15, 20260115)
        cal_m = _CALVER_RE.match(core_num) or _COMPACT_DATE_RE.match(core_num)
        if cal_m or version_scheme_hint == "calver":
            m_cal = _CALVER_RE.match(core_num) or _COMPACT_DATE_RE.match(core_num)
            if m_cal:
                yr = int(m_cal.group(1))
                mo = int(m_cal.group(2))
                dy = int(m_cal.group(3)) if m_cal.lastindex and m_cal.lastindex >= 3 and m_cal.group(3) else None
                norm_str = f"{yr}.{mo:02d}" + (f".{dy:02d}" if dy is not None else "")
                return NormalizedVersionDetail(
                    original_version=orig,
                    normalized_version=norm_str,
                    major=yr,
                    minor=mo,
                    patch=dy,
                    build_or_revision=build_id,
                    release_channel=channel,
                    distribution_suffix=distro_suffix,
                    version_format=VersionFormat.CALVER,
                    parsing_result="parsed_calver",
                    parsing_confidence=0.90,
                    version_id_confidence=_confidence_from_source(source_confidence_kind, has_patch=(dy is not None)),
                    normalization_method="calver_parser",
                )

        # 4. OpenSSH p-release format (e.g. 8.9p1 -> major=8, minor=9, patch=None, build_or_revision="p1")
        op_m = _OPENSSH_RE.match(core_num)
        if op_m:
            maj, min_v, p_tag = int(op_m.group("major")), int(op_m.group("minor")), op_m.group("p").lower()
            return NormalizedVersionDetail(
                original_version=orig,
                normalized_version=f"{maj}.{min_v}{p_tag}",
                major=maj,
                minor=min_v,
                patch=None,
                build_or_revision=p_tag + (f"+{build_id}" if build_id else ""),
                release_channel=channel,
                distribution_suffix=distro_suffix,
                version_format=VersionFormat.OPENSSH_P_RELEASE,
                parsing_result="parsed_exact",
                parsing_confidence=0.95,
                version_id_confidence=_confidence_from_source(source_confidence_kind, has_patch=True),
                normalization_method="openssh_p_parser",
            )

        # 5. SemVer, 2-part partial (X.Y), or major-only (X) — STRICT NON-FABRICATION!
        sp_m = _SEMVER_OR_PARTIAL_RE.match(core_num)
        if sp_m:
            maj = int(sp_m.group("major"))
            min_v = int(sp_m.group("minor")) if sp_m.group("minor") is not None else None
            pat = int(sp_m.group("patch")) if sp_m.group("patch") is not None else None
            rev = sp_m.group("rev")

            if min_v is None:
                v_fmt = VersionFormat.MAJOR_ONLY
                p_res = "parsed_partial"
                norm_s = f"{maj}"
                conf = 0.55
                id_conf = VersionIdentificationConfidence.MAJOR_ONLY
            elif pat is None:
                v_fmt = VersionFormat.PARTIAL_MAJOR_MINOR
                p_res = "parsed_partial"
                # STRICT: 5.4 MUST remain "5.4", NEVER fabricated as "5.4.0"
                norm_s = f"{maj}.{min_v}"
                conf = 0.78
                id_conf = _confidence_from_source(source_confidence_kind, has_patch=False)
            else:
                v_fmt = VersionFormat.DISTRO_PACKAGE if distro_suffix else VersionFormat.SEMVER
                p_res = "parsed_exact"
                norm_s = f"{maj}.{min_v}.{pat}"
                conf = 0.96
                id_conf = _confidence_from_source(source_confidence_kind, has_patch=True)

            combined_rev = rev or build_id
            if rev and build_id:
                combined_rev = f"{rev}+{build_id}"

            return NormalizedVersionDetail(
                original_version=orig,
                normalized_version=norm_s,
                major=maj,
                minor=min_v,
                patch=pat,
                build_or_revision=combined_rev,
                release_channel=channel,
                distribution_suffix=distro_suffix,
                version_format=v_fmt,
                parsing_result=p_res,
                parsing_confidence=conf,
                version_id_confidence=id_conf,
                normalization_method="strict_numeric_parser",
            )

        # 6. Completely unparseable custom token
        return NormalizedVersionDetail(
            original_version=orig,
            normalized_version=None,
            release_channel=ReleaseChannel.UNKNOWN,
            version_format=VersionFormat.UNKNOWN_UNPARSEABLE,
            parsing_result="unparseable",
            parsing_confidence=0.10,
            version_id_confidence=VersionIdentificationConfidence.UNVERIFIED,
            normalization_method="fallback_unparseable",
        )

    @classmethod
    def version_tuple(cls, detail: NormalizedVersionDetail) -> Optional[Tuple[int, int, int]]:
        if detail.major is None:
            return None
        return (detail.major, detail.minor if detail.minor is not None else -1, detail.patch if detail.patch is not None else -1)

    @classmethod
    def compare_versions(
        cls,
        detected: NormalizedVersionDetail,
        latest_known_str: Optional[str],
        latest_supported_str: Optional[str] = None,
        matched_policy: Optional[LifecyclePolicyBranch] = None,
    ) -> Tuple[VersionComparisonOutcome, str]:
        if detected.major is None or detected.version_format in (
            VersionFormat.VERSION_RANGE,
            VersionFormat.UNKNOWN_UNPARSEABLE,
        ):
            if matched_policy and matched_policy.lifecycle_status in (LifecycleStatus.END_OF_LIFE, LifecycleStatus.UNSUPPORTED):
                return (
                    VersionComparisonOutcome.PAST_PUBLISHED_SUPPORT_DATE,
                    "Detected partial/range version falls within a branch past its published support date.",
                )
            return (
                VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE,
                "Detected version is absent, unparseable, or a broad range; exact version ordering is inconclusive.",
            )

        if matched_policy and matched_policy.lifecycle_status in (LifecycleStatus.END_OF_LIFE, LifecycleStatus.UNSUPPORTED):
            return (
                VersionComparisonOutcome.PAST_PUBLISHED_SUPPORT_DATE,
                f"Detected branch '{matched_policy.branch_cycle}' is past its published support/EOL date ({matched_policy.eol_effective_date or matched_policy.security_support_end or 'published'}).".strip(),
            )

        if not latest_known_str:
            return (
                VersionComparisonOutcome.LIFECYCLE_UNAVAILABLE,
                "No authoritative latest release string available for version comparison.",
            )

        latest_det = cls.parse_version(latest_known_str)
        # Prevent cross-scheme ordering mistakes (e.g., SemVer vs CalVer)
        if detected.version_format == VersionFormat.CALVER and latest_det.version_format != VersionFormat.CALVER:
            return (
                VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE,
                "Incompatible versioning schemes (CalVer vs SemVer); numeric comparison withheld.",
            )
        if detected.version_format != VersionFormat.CALVER and latest_det.version_format == VersionFormat.CALVER:
            return (
                VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE,
                "Incompatible versioning schemes (SemVer vs CalVer); numeric comparison withheld.",
            )

        if latest_det.major is None:
            return (
                VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE,
                f"Latest reference version '{latest_known_str}' could not be structurally parsed.",
            )

        # Partial version comparison safety: if detected is 5.4 (minor only) and latest is 5.4.9,
        # never fabricate patch=0 to declare equal or strictly older if minor matches!
        if detected.minor is not None and detected.patch is None and latest_det.patch is not None:
            if (detected.major, detected.minor) == (latest_det.major, latest_det.minor):
                return (
                    VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE,
                    f"Detected partial version '{detected.normalized_version}' matches major.minor of latest '{latest_known_str}' but lacks patch detail.",
                )
            if (detected.major, detected.minor) < (latest_det.major, latest_det.minor):
                return (
                    VersionComparisonOutcome.NEWER_SUPPORTED_RELEASE_AVAILABLE,
                    f"Newer supported release '{latest_known_str}' exists beyond detected '{detected.normalized_version}'.",
                )

        if detected.minor is None and detected.major == latest_det.major:
            return (
                VersionComparisonOutcome.VERSION_COMPARISON_INCONCLUSIVE,
                f"Major-only version '{detected.major}' is too coarse to compare against '{latest_known_str}'.",
            )

        d_tup = (detected.major, detected.minor or 0, detected.patch or 0)
        l_tup = (latest_det.major, latest_det.minor or 0, latest_det.patch or 0)

        # OpenSSH p-tag adjustment when X.Y matches cleanly
        if detected.version_format == VersionFormat.OPENSSH_P_RELEASE and latest_det.version_format == VersionFormat.OPENSSH_P_RELEASE:
            dp = _extract_p_num(detected.build_or_revision)
            lp = _extract_p_num(latest_det.build_or_revision)
            d_tup = (detected.major, detected.minor or 0, dp)
            l_tup = (latest_det.major, latest_det.minor or 0, lp)

        if matched_policy and matched_policy.lifecycle_status in (
            LifecycleStatus.MAINTENANCE_ONLY,
            LifecycleStatus.SECURITY_MAINTENANCE_ONLY,
        ):
            if d_tup < l_tup:
                return (
                    VersionComparisonOutcome.MAINTENANCE_ONLY_BRANCH,
                    f"Detected version sits on maintenance branch '{matched_policy.branch_cycle}' and newer release '{latest_known_str}' is available.",
                )
            return (
                VersionComparisonOutcome.MAINTENANCE_ONLY_BRANCH,
                f"Detected branch '{matched_policy.branch_cycle}' is in maintenance-only support phase.",
            )

        if d_tup >= l_tup:
            return (
                VersionComparisonOutcome.CURRENT,
                f"Detected version '{detected.normalized_version}' matches or exceeds latest known release '{latest_known_str}'.",
            )

        if latest_supported_str:
            ls_det = cls.parse_version(latest_supported_str)
            if ls_det.major is not None:
                ls_tup = (ls_det.major, ls_det.minor or 0, ls_det.patch or 0)
                if d_tup < ls_tup:
                    return (
                        VersionComparisonOutcome.NEWER_SUPPORTED_RELEASE_AVAILABLE,
                        f"Newer supported release '{latest_supported_str}' is available (latest known: '{latest_known_str}').",
                    )

        return (
            VersionComparisonOutcome.NEWER_RELEASE_AVAILABLE,
            f"Newer release '{latest_known_str}' is available according to lifecycle source metadata.",
        )

    @classmethod
    def match_policy_branch(
        cls,
        detail: NormalizedVersionDetail,
        policies: List[LifecyclePolicyBranch],
    ) -> Optional[LifecyclePolicyBranch]:
        """Match detected parsed version against lifecycle branch policies carefully."""
        if not policies or detail.major is None:
            return None

        # 1. Exact major.minor match (e.g., "3.12", "1.24", "4.2", "8.2")
        if detail.minor is not None:
            mm = f"{detail.major}.{detail.minor}"
            mm_zero = f"{detail.major}.{detail.minor:02d}" if detail.version_format == VersionFormat.CALVER else mm
            for pol in policies:
                if pol.branch_cycle.strip().lower() in (mm, mm_zero):
                    return pol

        # 2. Exact major match (e.g., "20", "18", "16", "17", "8")
        m_str = str(detail.major)
        for pol in policies:
            c = pol.branch_cycle.strip().lower().lstrip("v")
            if c == m_str or c == f"{m_str}.x":
                return pol

        # 3. Prefix match for range or CalVer
        return None


def _extract_p_num(rev: Optional[str]) -> int:
    if not rev:
        return 0
    m = re.search(r"p(\d+)", rev, re.IGNORECASE)
    return int(m.group(1)) if m else 0


def _confidence_from_source(source_kind: Optional[str], *, has_patch: bool) -> VersionIdentificationConfidence:
    k = (source_kind or "").lower()
    if k in ("explicit", "explicit_disclosed", "direct", "exact_confirmed_direct"):
        return VersionIdentificationConfidence.EXACT_CONFIRMED_DIRECT if has_patch else VersionIdentificationConfidence.INFERRED_FINGERPRINT
    if k in ("provider", "provider_reported", "exact_provider_reported"):
        return VersionIdentificationConfidence.EXACT_PROVIDER_REPORTED
    if not has_patch:
        return VersionIdentificationConfidence.INFERRED_FINGERPRINT
    return VersionIdentificationConfidence.INFERRED_FINGERPRINT if k else VersionIdentificationConfidence.EXACT_CONFIRMED_DIRECT
