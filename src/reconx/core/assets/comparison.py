"""ReconX Stage 31 — Asset Change Detection & Historical Comparison.

Compares current web asset observations against historical archive URLs (Stage 27)
and previous scan snapshots to detect added, modified, drift, or unobserved assets.
"""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional, Set

from reconx.core.assets.models import (
    AssetChangeRecord,
    AssetChangeType,
    WebAsset,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer


class AssetChangeDetector:
    """Computes differential changes across web asset executions and temporal archives."""

    @classmethod
    def compare_against_historical(
        cls,
        current_assets: List[WebAsset],
        historical_urls: List[str],
    ) -> List[AssetChangeRecord]:
        """Compare current discovered assets against historical archive URL records."""
        changes: List[AssetChangeRecord] = []
        current_url_map = {a.normalized_url: a for a in current_assets}
        historical_norm_set: Set[str] = set()

        for h_url in historical_urls:
            norm_h = AssetIdentityNormalizer.normalize_url(h_url)
            if norm_h:
                historical_norm_set.add(norm_h)

        # 1. Assets in current collection
        for norm_url, asset in current_url_map.items():
            if norm_url in historical_norm_set:
                changes.append(
                    AssetChangeRecord(
                        change_id=f"chg_{uuid.uuid4().hex[:12]}",
                        asset_url=asset.url,
                        change_type=AssetChangeType.PREVIOUSLY_OBSERVED,
                        current_value=asset.hash_sha256 or "present",
                        previous_value="archived_record",
                        details={"category": asset.category.value, "is_historical_match": True},
                    )
                )
            else:
                changes.append(
                    AssetChangeRecord(
                        change_id=f"chg_{uuid.uuid4().hex[:12]}",
                        asset_url=asset.url,
                        change_type=AssetChangeType.NEW_ASSET,
                        current_value=asset.hash_sha256 or "present",
                        previous_value=None,
                        details={"category": asset.category.value, "reason": "Not found in historical archive"},
                    )
                )

        # 2. Historical URLs that were not observed currently
        for h_norm in historical_norm_set:
            if h_norm not in current_url_map:
                # Only track if it looks like a static asset extension
                ext = AssetIdentityNormalizer.extract_extension(h_norm)
                if ext in {".js", ".css", ".png", ".jpg", ".jpeg", ".woff", ".woff2", ".pdf", ".svg"}:
                    changes.append(
                        AssetChangeRecord(
                            change_id=f"chg_{uuid.uuid4().hex[:12]}",
                            asset_url=h_norm,
                            change_type=AssetChangeType.HISTORICAL_ONLY,
                            current_value=None,
                            previous_value="historical_archive_entry",
                            details={"extension": ext, "status": "Not observed in current collection"},
                        )
                    )

        return changes

    @classmethod
    def compare_snapshots(
        cls,
        current_assets: List[WebAsset],
        previous_assets: List[WebAsset],
    ) -> List[AssetChangeRecord]:
        """Compute delta between current and previous scan snapshots."""
        changes: List[AssetChangeRecord] = []
        prev_map = {a.normalized_url: a for a in previous_assets}
        curr_map = {a.normalized_url: a for a in current_assets}

        # Check additions and modifications
        for norm_url, curr in curr_map.items():
            if norm_url not in prev_map:
                changes.append(
                    AssetChangeRecord(
                        change_id=f"chg_{uuid.uuid4().hex[:12]}",
                        asset_url=curr.url,
                        change_type=AssetChangeType.NEW_ASSET,
                        current_value=curr.hash_sha256,
                        previous_value=None,
                        details={"category": curr.category.value},
                    )
                )
            else:
                prev = prev_map[norm_url]
                if curr.hash_sha256 and prev.hash_sha256 and curr.hash_sha256 != prev.hash_sha256:
                    changes.append(
                        AssetChangeRecord(
                            change_id=f"chg_{uuid.uuid4().hex[:12]}",
                            asset_url=curr.url,
                            change_type=AssetChangeType.HASH_CHANGED,
                            current_value=curr.hash_sha256,
                            previous_value=prev.hash_sha256,
                            details={"size_curr": curr.content_length, "size_prev": prev.content_length},
                        )
                    )
                elif curr.content_length and prev.content_length and curr.content_length != prev.content_length:
                    changes.append(
                        AssetChangeRecord(
                            change_id=f"chg_{uuid.uuid4().hex[:12]}",
                            asset_url=curr.url,
                            change_type=AssetChangeType.SIZE_CHANGED,
                            current_value=str(curr.content_length),
                            previous_value=str(prev.content_length),
                            details={},
                        )
                    )
                else:
                    changes.append(
                        AssetChangeRecord(
                            change_id=f"chg_{uuid.uuid4().hex[:12]}",
                            asset_url=curr.url,
                            change_type=AssetChangeType.PREVIOUSLY_OBSERVED,
                            current_value=curr.hash_sha256,
                            previous_value=prev.hash_sha256,
                            details={},
                        )
                    )

        # Check unobserved assets
        for norm_url, prev in prev_map.items():
            if norm_url not in curr_map:
                changes.append(
                    AssetChangeRecord(
                        change_id=f"chg_{uuid.uuid4().hex[:12]}",
                        asset_url=prev.url,
                        change_type=AssetChangeType.NOT_OBSERVED_CURRENT,
                        current_value=None,
                        previous_value=prev.hash_sha256,
                        details={"category": prev.category.value},
                    )
                )

        return changes
