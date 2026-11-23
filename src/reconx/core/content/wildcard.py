"""ReconX Stage 28 — Wildcard and Soft-404 Detection Engine.

Dispatches bounded, randomized baseline queries to identify wildcard routing,
catch-all applications, and misleading 200 OK soft-404 error pages.
"""

from __future__ import annotations

import logging
import uuid
from typing import List, Optional
import httpx

from reconx.core.content.fingerprint import ResponseFingerprinter
from reconx.core.content.models import (
    ResponseFingerprint,
    Soft404Evidence,
    WildcardConfidence,
    WildcardEvidence,
)

logger = logging.getLogger("reconx.core.content.wildcard")


class WildcardDetector:
    """Executes baseline probes to establish wildcard behavior and soft-404 criteria."""

    SOFT_404_INDICATORS = [
        "not found", "404", "does not exist", "page missing",
        "error 404", "cannot be found", "nothing here", "unauthorized",
    ]

    @classmethod
    def generate_baseline_paths(cls, count: int = 3) -> List[str]:
        """Generate unpredictable pseudo-random non-existent paths."""
        return [
            f"/reconx_baseline_{uuid.uuid4().hex[:12]}",
            f"/path_missing_{uuid.uuid4().hex[:10]}/",
            f"/probe_{uuid.uuid4().hex[:8]}.html",
        ][:count]

    @classmethod
    async def evaluate_target(
        cls,
        base_url: str,
        client: httpx.AsyncClient,
    ) -> tuple[WildcardEvidence, Optional[Soft404Evidence], Optional[ResponseFingerprint]]:
        """Probe the target with baseline random paths and classify wildcard/soft-404 status."""
        baseline_paths = cls.generate_baseline_paths(3)
        target_clean = base_url.rstrip("/")

        fingerprints: List[ResponseFingerprint] = []
        statuses: List[int] = []
        lengths: List[int] = []
        hashes: List[str] = []

        for p in baseline_paths:
            probe_url = f"{target_clean}{p}"
            try:
                resp = await client.get(probe_url, follow_redirects=True)
                body = resp.content
                fp = ResponseFingerprinter.compute_fingerprint(resp.status_code, dict(resp.headers), body)
                fingerprints.append(fp)
                statuses.append(resp.status_code)
                lengths.append(len(body))
                hashes.append(fp.body_hash)
            except Exception as exc:
                logger.debug(f"Baseline probe failed for {probe_url}: {exc}")

        if not fingerprints:
            return (
                WildcardEvidence(
                    target=base_url,
                    baseline_paths=baseline_paths,
                    detected_confidence=WildcardConfidence.INCONCLUSIVE,
                    explanation="Baseline network queries failed or timed out.",
                ),
                None,
                None,
            )

        # Baseline evaluation
        all_404 = all(s in (404, 410) for s in statuses)
        if all_404:
            return (
                WildcardEvidence(
                    target=base_url,
                    baseline_paths=baseline_paths,
                    status_codes=statuses,
                    content_lengths=lengths,
                    body_hashes=hashes,
                    detected_confidence=WildcardConfidence.NO_WILDCARD,
                    explanation="Target reliably returned RFC 404/410 for non-existent paths.",
                ),
                None,
                None,
            )

        # Non-404 baseline behavior detected
        first_fp = fingerprints[0]
        all_same_status = all(s == statuses[0] for s in statuses)
        all_same_hash = len(set(hashes)) == 1

        # Check for confirmed wildcard
        if all_same_status and (all_same_hash or statuses[0] == 200):
            confidence = WildcardConfidence.CONFIRMED_WILDCARD
            explanation = (
                f"Target returned identical HTTP {statuses[0]} responses for randomized non-existent paths. "
                "Catch-all routing or wildcard DNS/application handler is active."
            )
        elif all_same_status:
            confidence = WildcardConfidence.PROBABLE_WILDCARD
            explanation = f"Target returned uniform HTTP {statuses[0]} for random paths with slight body variance."
        else:
            confidence = WildcardConfidence.NO_WILDCARD
            explanation = "Responses to non-existent paths varied inconsistently."

        wildcard_ev = WildcardEvidence(
            target=base_url,
            baseline_paths=baseline_paths,
            status_codes=statuses,
            content_lengths=lengths,
            body_hashes=hashes,
            detected_confidence=confidence,
            explanation=explanation,
        )

        # Check for Soft-404 (status 200 but semantic error page)
        soft_404_ev = None
        if statuses[0] == 200:
            title_text = (first_fp.page_title or "").lower()
            is_soft = any(ind in title_text for ind in cls.SOFT_404_INDICATORS)
            soft_404_ev = Soft404Evidence(
                target=base_url,
                baseline_path=baseline_paths[0],
                status_code=statuses[0],
                content_length=lengths[0],
                body_hash=hashes[0],
                title=first_fp.page_title,
                similarity_score=1.0,
                explanation=(
                    "Target returns HTTP 200 OK for random non-existent paths with "
                    f"soft-404 characteristics: '{first_fp.page_title}'."
                ) if is_soft else "Target returns HTTP 200 OK for random paths (SPA fallback or default view).",
            )

        return wildcard_ev, soft_404_ev, first_fp

    @classmethod
    def matches_baseline(
        cls,
        candidate_fp: ResponseFingerprint,
        baseline_fp: Optional[ResponseFingerprint],
        threshold: float = 0.85,
    ) -> bool:
        """Test if a candidate response matches the baseline non-existent response."""
        if not baseline_fp:
            return False
        similarity = ResponseFingerprinter.calculate_similarity(candidate_fp, baseline_fp)
        return similarity >= threshold
