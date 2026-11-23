"""ReconX Stage 29 — Virtual Host Differential Response Comparator.

Compares candidate HTTP Host-header and TLS responses against default baseline responses
to distinguish distinct virtual host applications from default fallbacks, canonical
redirections, edge errors, and identical server defaults.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from reconx.core.vhost.models import (
    HostHeaderObservation,
    VirtualHostComparisonReport,
    VirtualHostComparisonStatus,
)

logger = logging.getLogger("reconx.core.vhost.comparator")


class VirtualHostResponseComparator:
    """Compares candidate HTTP responses against baseline default host responses."""

    def __init__(self, similarity_threshold: float = 0.85):
        self.similarity_threshold = similarity_threshold

    def compare(
        self,
        candidate_obs: HostHeaderObservation,
        baseline_obs: HostHeaderObservation,
    ) -> VirtualHostComparisonReport:
        """Compare candidate response against baseline default host."""
        report = VirtualHostComparisonReport(
            candidate_hostname=candidate_obs.host_header,
            target_ip=candidate_obs.target_ip,
            target_port=candidate_obs.target_port,
            scheme=candidate_obs.scheme,
        )

        # Handle errors or unreachable candidates
        if candidate_obs.error or candidate_obs.status_code == 0:
            report.status_diff = True
            report.similarity_score = 0.0
            report.body_hash_match = False
            report.comparison_status = VirtualHostComparisonStatus.ERROR_OR_FILTERED
            report.details["reason"] = candidate_obs.error or "No HTTP response received"
            return report

        # If baseline had an error, any valid response is distinct
        if baseline_obs.error or baseline_obs.status_code == 0:
            report.status_diff = True
            report.similarity_score = 0.0
            report.body_hash_match = False
            report.comparison_status = VirtualHostComparisonStatus.DISTINCT_VHOST
            report.details["reason"] = "Baseline failed, candidate responded"
            return report

        # 1. Exact body hash match
        if candidate_obs.body_sha256 and baseline_obs.body_sha256 and candidate_obs.body_sha256 == baseline_obs.body_sha256:
            report.body_hash_match = True
            report.similarity_score = 1.0
            report.length_diff = 0
            report.length_ratio = 1.0
            report.comparison_status = VirtualHostComparisonStatus.IDENTICAL_TO_DEFAULT
            return report

        report.body_hash_match = False

        # 2. Check canonical redirects
        if candidate_obs.status_code in (301, 302, 307, 308) and candidate_obs.redirect_target:
            report.status_diff = (candidate_obs.status_code != baseline_obs.status_code)
            report.comparison_status = VirtualHostComparisonStatus.REDIRECT_TO_CANONICAL
            report.similarity_score = 0.3
            report.details["redirect_target"] = candidate_obs.redirect_target
            return report

        # 3. Status diff
        status_diff = (candidate_obs.status_code != baseline_obs.status_code)
        report.status_diff = status_diff

        # 4. Length diff & ratio
        base_len = max(baseline_obs.content_length, 1)
        cand_len = candidate_obs.content_length
        len_diff = abs(cand_len - base_len)
        len_ratio = round(cand_len / base_len, 4)
        report.length_diff = len_diff
        report.length_ratio = len_ratio

        # 5. Title diff
        cand_title = (candidate_obs.title or "").strip().lower()
        base_title = (baseline_obs.title or "").strip().lower()
        title_diff = (cand_title != base_title) if (cand_title or base_title) else False
        report.title_diff = title_diff

        # 6. Significant header differences
        sig_headers = ["location", "server", "content-type", "x-powered-by", "set-cookie"]
        headers_diff = []
        for h in sig_headers:
            cand_val = candidate_obs.headers.get(h, "").lower()
            base_val = baseline_obs.headers.get(h, "").lower()
            if cand_val != base_val:
                headers_diff.append(h)
        report.headers_diff = headers_diff

        # 7. Calculate similarity score (1.0 = identical, 0.0 = completely different)
        score = 1.0
        if status_diff:
            score -= 0.40
        if title_diff:
            score -= 0.30
        if len_diff > 100 or abs(1.0 - len_ratio) > 0.15:
            score -= 0.20
        if headers_diff:
            score -= min(0.05 * len(headers_diff), 0.10)

        score = max(0.0, min(1.0, round(score, 3)))
        report.similarity_score = score

        # 8. Comparison verdict
        if score >= self.similarity_threshold:
            report.comparison_status = VirtualHostComparisonStatus.IDENTICAL_TO_DEFAULT
        elif candidate_obs.status_code in (400, 403, 404) and baseline_obs.status_code == 200:
            report.comparison_status = VirtualHostComparisonStatus.ERROR_OR_FILTERED
        else:
            report.comparison_status = VirtualHostComparisonStatus.DISTINCT_VHOST

        report.details["score_breakdown"] = {
            "status_diff": status_diff,
            "title_diff": title_diff,
            "length_diff": len_diff,
            "headers_diff_count": len(headers_diff),
        }

        return report
