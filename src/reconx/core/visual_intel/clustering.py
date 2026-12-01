"""
ReconX Stage 48 — Visual Similarity Clustering & Stage 45 Historical Comparison Engine.

Safeguards:
- Two visually similar pages NEVER collapse into one canonical page/app automatically
- Missing screenshots NEVER fabricate deleted-page assertions
- Viewport & rendering engine changes are explicitly marked
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

from reconx.core.visual_intel.fingerprints import classify_similarity_level, compare_visual_captures
from reconx.core.visual_intel.models import (
    CaptureStatus,
    SimilarityLevel,
    VisualCaptureRecord,
    VisualChangeType,
    VisualComparisonResult,
    VisualFingerprint,
    VisualSimilarityCluster,
)
from reconx.core.visual_intel.storage import VisualArtifactStore


class VisualSimilarityAndHistoryEngine:
    """Clusters visually similar pages cleanly and compares Stage 45 historical captures."""

    @staticmethod
    def build_clusters(
        *,
        captures: List[VisualCaptureRecord],
        fingerprints_by_cap: Dict[str, VisualFingerprint],
        bytes_by_cap: Dict[str, bytes],
        threshold: float = 0.80,
        workspace_id: str = "default",
        target_scope: str = "default",
    ) -> List[VisualSimilarityCluster]:
        valid_caps = [
            c for c in captures
            if c.capture_status in (CaptureStatus.CAPTURED, CaptureStatus.DEDUP_REUSED)
            and c.capture_id in fingerprints_by_cap
            and c.capture_id in bytes_by_cap
        ]
        n = len(valid_caps)
        if n < 2:
            return []

        adj: Dict[str, set[str]] = {c.capture_id: set() for c in valid_caps}
        best_scores: Dict[Tuple[str, str], float] = {}
        for i in range(n):
            ca = valid_caps[i]
            for j in range(i + 1, n):
                cb = valid_caps[j]
                cmp = compare_visual_captures(
                    cap_a=ca,
                    fp_a=fingerprints_by_cap[ca.capture_id],
                    bytes_a=bytes_by_cap[ca.capture_id],
                    cap_b=cb,
                    fp_b=fingerprints_by_cap[cb.capture_id],
                    bytes_b=bytes_by_cap[cb.capture_id],
                    generate_diff_overlay=False,
                    workspace_id=workspace_id,
                    target_scope=target_scope,
                )
                if cmp.comparable and cmp.similarity_score >= threshold:
                    adj[ca.capture_id].add(cb.capture_id)
                    adj[cb.capture_id].add(ca.capture_id)
                    best_scores[(ca.capture_id, cb.capture_id)] = cmp.similarity_score

        cap_by_id = {c.capture_id: c for c in valid_caps}
        visited: set[str] = set()
        clusters: List[VisualSimilarityCluster] = []
        idx = 0
        for c in valid_caps:
            cid = c.capture_id
            if cid in visited or not adj[cid]:
                continue
            # Connected component BFS
            comp: List[str] = []
            q = [cid]
            visited.add(cid)
            while q:
                cur = q.pop(0)
                comp.append(cur)
                for nxt in adj[cur]:
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append(nxt)
            if len(comp) < 2:
                continue
            idx += 1
            hosts = sorted({(urlparse(cap_by_id[m].url).hostname or cap_by_id[m].url).lower() for m in comp})
            edge_scores = [
                best_scores.get((a, b)) or best_scores.get((b, a))
                for i_a, a in enumerate(comp)
                for b in comp[i_a + 1 :]
                if (a, b) in best_scores or (b, a) in best_scores
            ]
            avg_sim = sum(edge_scores) / max(1, len(edge_scores))
            clusters.append(
                VisualSimilarityCluster(
                    workspace_id=workspace_id,
                    target_scope=target_scope,
                    cluster_label=f"Visual Group #{idx}: {hosts[0]}" + (f" (+{len(hosts)-1} hosts)" if len(hosts) > 1 else ""),
                    similarity_level=classify_similarity_level(avg_sim, comparable=True),
                    threshold_used=threshold,
                    member_capture_ids=comp,
                    member_hosts=hosts,
                    feature_explanation=(
                        f"Grouped {len(comp)} captures across {len(hosts)} host(s) with avg similarity {avg_sim:.2f} "
                        f">= {threshold:.2f}; distinct page identities preserved (similarity != ownership)."
                    ),
                )
            )
        return clusters

    @staticmethod
    def compare_snapshots(
        *,
        baseline_cap: Optional[VisualCaptureRecord],
        baseline_fp: Optional[VisualFingerprint],
        baseline_bytes: Optional[bytes],
        current_cap: Optional[VisualCaptureRecord],
        current_fp: Optional[VisualFingerprint],
        current_bytes: Optional[bytes],
        baseline_text: str = "",
        current_text: str = "",
        artifact_store: Optional[VisualArtifactStore] = None,
        generate_diff_overlay: bool = True,
        workspace_id: str = "default",
        target_scope: str = "default",
    ) -> VisualComparisonResult:
        # Strict Stage 45 safeguard: missing capture NEVER proves deletion!
        if baseline_cap and not current_cap:
            return VisualComparisonResult(
                workspace_id=workspace_id,
                target_scope=target_scope,
                baseline_capture_id=baseline_cap.capture_id,
                current_capture_id="missing",
                snapshot_baseline_id=baseline_cap.snapshot_id,
                change_classification=VisualChangeType.NO_LONGER_OBSERVED,
                comparable=False,
                evidence_summary="URL absent from current capture batch (marked no_longer_observed; deletion not inferred).",
            )
        if not baseline_cap or not current_cap:
            return VisualComparisonResult(
                workspace_id=workspace_id,
                target_scope=target_scope,
                baseline_capture_id=baseline_cap.capture_id if baseline_cap else "none",
                current_capture_id=current_cap.capture_id if current_cap else "none",
                change_classification=VisualChangeType.NOT_COMPARABLE,
                comparable=False,
                evidence_summary="Insufficient baseline/current capture pair.",
            )

        res = compare_visual_captures(
            cap_a=baseline_cap,
            fp_a=baseline_fp,
            bytes_a=baseline_bytes,
            cap_b=current_cap,
            fp_b=current_fp,
            bytes_b=current_bytes,
            artifact_store=artifact_store,
            generate_diff_overlay=generate_diff_overlay,
            workspace_id=workspace_id,
            target_scope=target_scope,
        )
        # Refine visible text delta when image hash is close but extracted visible text shifted cleanly
        b_words = set((baseline_text or "").lower().split())
        c_words = set((current_text or "").lower().split())
        if b_words and c_words:
            jaccard = len(b_words & c_words) / float(len(b_words | c_words) or 1)
            if jaccard < 0.75 and res.change_classification == VisualChangeType.MINOR_VISUAL_CHANGE:
                res.change_classification = VisualChangeType.VISIBLE_TEXT_CHANGE
                res.evidence_summary += f"; visible_text_jaccard={jaccard:.2f}"
        return res
