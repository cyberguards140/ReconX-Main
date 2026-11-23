"""
ReconX Stage 24 — HTTP Response Fingerprinting & Historical Delta Tracking Engine.
Computes reproducible response fingerprints, performs differential response comparisons across hosts/ports,
and tracks historical infrastructure evolutions over time with confidence ratings.
"""

from __future__ import annotations

import difflib
import hashlib
from typing import Any, Dict, List, Optional

from reconx.core.http.models import (
    ChangeConfidence,
    HttpHistoricalDiff,
    HttpResponseComparison,
    HttpResponseObservation,
    ResponseFingerprint,
)


class HttpHistoryEngine:
    """Manages response fingerprinting, cross-host comparisons, and historical change deltas."""

    @staticmethod
    def compute_fingerprint(
        status_code: int,
        content_type: Optional[str],
        body_length: int,
        headers: Dict[str, str],
        body_sha256: str = "",
        server_indicator: Optional[str] = None,
    ) -> ResponseFingerprint:
        """Constructs a deterministic SHA-256 response fingerprint."""
        norm_type = (content_type or "unknown").split(";")[0].strip().lower()
        sorted_header_names = ",".join(sorted(k.lower() for k in headers.keys()))
        hdr_names_hash = hashlib.sha256(sorted_header_names.encode()).hexdigest()[:16]

        server_str = (server_indicator or headers.get("server") or "").strip().lower()

        seed = f"{status_code}:{norm_type}:{body_length}:{hdr_names_hash}:{body_sha256}:{server_str}"
        fingerprint_id = f"resp-{hashlib.sha256(seed.encode()).hexdigest()[:24]}"

        return ResponseFingerprint(
            fingerprint_id=fingerprint_id,
            status_code=status_code,
            content_type=norm_type,
            body_length=body_length,
            header_names_hash=hdr_names_hash,
            body_hash=body_sha256,
            server_indicator=server_str or None,
        )

    @staticmethod
    def compare_responses(
        obs_a: HttpResponseObservation,
        obs_b: HttpResponseObservation,
    ) -> HttpResponseComparison:
        """Compares two HTTP response observations across hosts, schemes, or ports."""
        is_exact = bool(
            obs_a.fingerprint and obs_b.fingerprint and obs_a.fingerprint.fingerprint_id == obs_b.fingerprint.fingerprint_id
        )

        status_match = obs_a.status_code == obs_b.status_code
        content_type_match = obs_a.content_type_declared == obs_b.content_type_declared

        # Technology comparison
        techs_a = {t.technology_name for t in obs_a.technologies}
        techs_b = {t.technology_name for t in obs_b.technologies}
        shared_techs = sorted(techs_a.intersection(techs_b))
        only_in_a = sorted(techs_a - techs_b)
        only_in_b = sorted(techs_b - techs_a)

        # Header differences
        hdr_keys_a = set(obs_a.headers.keys())
        hdr_keys_b = set(obs_b.headers.keys())
        all_keys = hdr_keys_a.union(hdr_keys_b)

        hdr_diffs: Dict[str, Any] = {}
        for k in sorted(all_keys):
            val_a = obs_a.headers.get(k)
            val_b = obs_b.headers.get(k)
            if val_a != val_b:
                hdr_diffs[k] = {"in_a": val_a, "in_b": val_b}

        # Similarity score calculation (0.0 to 1.0)
        score = 0.0
        if status_match:
            score += 0.3
        if content_type_match:
            score += 0.2
        if techs_a or techs_b:
            tech_sim = len(shared_techs) / max(len(techs_a.union(techs_b)), 1)
            score += 0.3 * tech_sim
        else:
            score += 0.3
        if obs_a.size_bytes == obs_b.size_bytes:
            score += 0.2
        elif max(obs_a.size_bytes, obs_b.size_bytes) > 0:
            delta_ratio = abs(obs_a.size_bytes - obs_b.size_bytes) / max(obs_a.size_bytes, obs_b.size_bytes)
            score += 0.2 * max(0.0, 1.0 - delta_ratio)

        similarity_score = round(min(1.0, score), 3)
        is_similar = is_exact or similarity_score >= 0.8

        body_delta = abs(obs_a.size_bytes - obs_b.size_bytes)

        return HttpResponseComparison(
            target_a=obs_a.target,
            target_b=obs_b.target,
            is_exact_match=is_exact,
            is_similar=is_similar,
            similarity_score=similarity_score,
            status_match=status_match,
            content_type_match=content_type_match,
            fingerprint_match=bool(obs_a.fingerprint and obs_b.fingerprint and obs_a.fingerprint.fingerprint_id == obs_b.fingerprint.fingerprint_id),
            shared_technologies=shared_techs,
            technologies_only_in_a=only_in_a,
            technologies_only_in_b=only_in_b,
            header_differences=hdr_diffs,
            body_delta_bytes=body_delta,
        )

    @staticmethod
    def track_historical_change(
        obs_prev: HttpResponseObservation,
        obs_curr: HttpResponseObservation,
    ) -> HttpHistoricalDiff:
        """Computes timeline changes and infrastructure deltas between previous and current observations."""
        status_changed = obs_prev.status_code != obs_curr.status_code
        redirect_changed = obs_prev.final_url != obs_curr.final_url

        server_prev = obs_prev.headers.get("server")
        server_curr = obs_curr.headers.get("server")
        server_changed = server_prev != server_curr

        techs_prev = {t.technology_name for t in obs_prev.technologies}
        techs_curr = {t.technology_name for t in obs_curr.technologies}
        added = sorted(techs_curr - techs_prev)
        removed = sorted(techs_prev - techs_curr)

        # Cookie attribute changes
        cookies_prev_names = {c.name for c in obs_prev.cookies}
        cookies_curr_names = {c.name for c in obs_curr.cookies}
        cookie_changed = cookies_prev_names != cookies_curr_names

        notes: List[str] = []
        if status_changed:
            notes.append(f"HTTP status code shifted from {obs_prev.status_code} to {obs_curr.status_code}")
        if redirect_changed:
            notes.append(f"Final URL redirected from {obs_prev.final_url} to {obs_curr.final_url}")
        if server_changed:
            notes.append(f"Server banner changed from '{server_prev}' to '{server_curr}'")
        if added:
            notes.append(f"New technologies observed: {', '.join(added)}")
        if removed:
            notes.append(f"Technologies no longer detected: {', '.join(removed)}")

        # Confidence rating
        if obs_curr.is_error:
            confidence = ChangeConfidence.TEMPORARY_FAILURE
        elif status_changed or server_changed or redirect_changed:
            confidence = ChangeConfidence.CONFIRMED
        elif added or removed:
            confidence = ChangeConfidence.PROBABLE
        else:
            confidence = ChangeConfidence.CONFIRMED

        return HttpHistoricalDiff(
            target=obs_curr.target,
            previous_timestamp=obs_prev.timestamp,
            current_timestamp=obs_curr.timestamp,
            status_changed=status_changed,
            old_status=obs_prev.status_code,
            new_status=obs_curr.status_code,
            redirect_changed=redirect_changed,
            server_changed=server_changed,
            old_server=server_prev,
            new_server=server_curr,
            technologies_added=added,
            technologies_removed=removed,
            cookie_attributes_changed=cookie_changed,
            change_confidence=confidence,
            notes=notes,
        )


http_history_engine = HttpHistoryEngine()
