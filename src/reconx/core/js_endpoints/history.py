"""ReconX Stage 33 — Historical Endpoint Differential Intelligence.

Compares current extracted JavaScript endpoint references against prior sessions or
Stage 27 historical URL archives to detect new, modified, or unobserved endpoint patterns.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from reconx.core.js_endpoints.models import JsEndpointReference


class JsEndpointHistoricalTracker:
    """Tracks and compares endpoint observations across temporal collection points."""

    @classmethod
    def compare_endpoints(
        cls,
        current_endpoints: List[JsEndpointReference],
        historical_urls: Optional[List[str]] = None,
        prior_endpoints: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """Produce temporal delta records comparing current endpoints with historical archives."""
        diff_records: List[Dict[str, Any]] = []
        now = datetime.now(timezone.utc).isoformat()

        # Build current endpoint lookup map by normalized path / URL
        current_map: Dict[str, JsEndpointReference] = {
            ep.normalized_endpoint: ep for ep in current_endpoints
        }

        # 1. Compare against Stage 27 historical archive URLs
        if historical_urls:
            hist_set: Set[str] = set()
            for h in historical_urls:
                norm_h = h.strip()
                if norm_h:
                    hist_set.add(norm_h)

            # A. In current and in history
            for norm_ep, ep in current_map.items():
                if norm_ep in hist_set:
                    diff_records.append({
                        "diff_id": f"hdiff_{uuid.uuid4().hex[:12]}",
                        "endpoint": norm_ep,
                        "status": "active_current_and_historical",
                        "category": ep.category.value,
                        "details": "Endpoint observed in current collection and confirmed in historical archives",
                        "detected_at": now,
                    })
                else:
                    diff_records.append({
                        "diff_id": f"hdiff_{uuid.uuid4().hex[:12]}",
                        "endpoint": norm_ep,
                        "status": "new_endpoint",
                        "category": ep.category.value,
                        "details": "Newly discovered endpoint absent from historical archives",
                        "detected_at": now,
                    })

            # B. In history but not currently observed
            for hist_item in hist_set:
                if hist_item not in current_map and any(kw in hist_item for kw in ("/api/", "/v1/", "/v2/", "/graphql")):
                    diff_records.append({
                        "diff_id": f"hdiff_{uuid.uuid4().hex[:12]}",
                        "endpoint": hist_item,
                        "status": "unobserved_historical_endpoint",
                        "category": "unknown",
                        "details": "Present in historical archive but unreferenced in current script collection",
                        "detected_at": now,
                    })

        # 2. Compare against prior extraction sessions if provided
        if prior_endpoints:
            prior_map: Dict[str, Dict[str, Any]] = {
                p.get("normalized_endpoint", ""): p for p in prior_endpoints if p.get("normalized_endpoint")
            }

            for norm_ep, ep in current_map.items():
                if norm_ep in prior_map:
                    prior_p = prior_map[norm_ep]
                    # Check for changed methods or parameters
                    prior_method = prior_p.get("http_method")
                    if prior_method and ep.http_method and prior_method != ep.http_method:
                        diff_records.append({
                            "diff_id": f"hdiff_{uuid.uuid4().hex[:12]}",
                            "endpoint": norm_ep,
                            "status": "modified_method",
                            "category": ep.category.value,
                            "details": f"HTTP method changed from '{prior_method}' to '{ep.http_method}'",
                            "detected_at": now,
                        })

        return diff_records
