"""ReconX Stage 32 — Historical JavaScript Inventory & Temporal Drift Tracking.

Correlates current JavaScript assets against historical web archives (Stage 27)
and prior scan snapshots to track script lifecycle drift and modifications.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Set

from reconx.core.assets.normalizer import AssetIdentityNormalizer
from reconx.core.js_discovery.models import (
    JsAssetInventoryItem,
    ScriptLifecycleStatus,
)


class JsHistoricalTracker:
    """Tracks JavaScript asset evolution against historical archive URLs and previous snapshots."""

    @classmethod
    def compare_historical_inventory(
        cls,
        current_items: List[JsAssetInventoryItem],
        historical_urls: List[str],
    ) -> List[Dict[str, Any]]:
        """Identify persistent, newly introduced, and unobserved historical scripts."""
        records: List[Dict[str, Any]] = []
        current_norm_map = {item.normalized_url: item for item in current_items}
        historical_norm_set: Set[str] = set()

        for h_url in historical_urls:
            norm_h = AssetIdentityNormalizer.normalize_url(h_url)
            if norm_h and norm_h.endswith((".js", ".mjs")):
                historical_norm_set.add(norm_h)

        # 1. Scripts in current collection
        for norm_url, item in current_norm_map.items():
            if norm_url in historical_norm_set:
                item.is_historical = True
                records.append({
                    "record_id": f"hist_{uuid.uuid4().hex[:12]}",
                    "url": item.url,
                    "normalized_url": norm_url,
                    "status": "persistent_script",
                    "details": "Asset present in current collection and confirmed in historical archives",
                    "detected_at": datetime.now(timezone.utc).isoformat(),
                })
            else:
                records.append({
                    "record_id": f"hist_{uuid.uuid4().hex[:12]}",
                    "url": item.url,
                    "normalized_url": norm_url,
                    "status": "new_script",
                    "details": "Asset observed in current collection but absent from historical archives",
                    "detected_at": datetime.now(timezone.utc).isoformat(),
                })

        # 2. Historical scripts absent from current collection
        for h_norm in historical_norm_set:
            if h_norm not in current_norm_map:
                records.append({
                    "record_id": f"hist_{uuid.uuid4().hex[:12]}",
                    "url": h_norm,
                    "normalized_url": h_norm,
                    "status": "unobserved_historical_script",
                    "details": "Present in historical archive but not referenced in current collection",
                    "detected_at": datetime.now(timezone.utc).isoformat(),
                })

        return records
