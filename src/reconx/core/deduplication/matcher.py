"""
ReconX Stage 43 — Multi-Strategy Explainable Duplicate Detection & Conflict Evaluator.

Implements:
1. Exact key matching (auto-associate eligible).
2. Structured multi-attribute matching (requires ALL distinguishing attributes non-missing & agreeing).
3. Source-aware cross-tool equivalence matching.
4. Content-hash correlation (relates assets without merging distinct URLs!).
5. Indexed lexical similarity candidate detection (NEVER auto-merged; surfaced for review).
6. Conflicting attribute detection (prevents unsafe merging cleanly).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from reconx.core.deduplication.models import (
    CanonicalEntityRecord,
    DedupConfig,
    DedupEntityType,
    IdentityConflictRecord,
    MatchCategory,
    MatchEvaluationRecord,
    MatchStrategy,
    NormalizationStatus,
    NormalizedRepresentation,
    RawObservationRecord,
)


def _trigrams(s: str) -> Set[str]:
    clean = (s or "").lower().strip()
    if len(clean) < 3:
        return {clean} if clean else set()
    return {clean[i : i + 3] for i in range(len(clean) - 2)}


def trigram_similarity(a: str, b: str) -> float:
    ta, tb = _trigrams(a), _trigrams(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    union = len(ta | tb)
    return round(inter / union, 4) if union else 0.0


class DuplicateMatcherEngine:
    """Evaluates raw/normalized observations against workspace canonical entity index."""

    CRITICAL_CONFLICT_FIELDS: Dict[DedupEntityType, Tuple[str, ...]] = {
        DedupEntityType.API_ENDPOINT: ("http_method", "origin", "path", "api_version", "application"),
        DedupEntityType.URL: ("scheme", "host", "port", "path"),
        DedupEntityType.NETWORK_SERVICE: ("host", "port", "protocol"),
        DedupEntityType.SOFTWARE_VERSION: ("product", "version", "scheme"),
        DedupEntityType.TOOL_VERSION: ("product", "version", "scheme"),
        DedupEntityType.DNS_RECORD: ("fqdn", "rrtype", "rdata"),
        DedupEntityType.EXECUTABLE_IDENTITY: ("tool_id", "path"),
    }

    @classmethod
    def evaluate_against_index(
        cls,
        *,
        obs: RawObservationRecord,
        norm: NormalizedRepresentation,
        existing_entities: Sequence[CanonicalEntityRecord],
        aliases_map: Dict[str, str],
        config: DedupConfig,
    ) -> Tuple[
        Optional[CanonicalEntityRecord],
        MatchEvaluationRecord,
        List[Tuple[CanonicalEntityRecord, float, List[str], List[str]]],
        List[IdentityConflictRecord],
    ]:
        """
        Compare `norm` against indexed canonical entities in the same workspace.
        Returns: (matched_entity_or_none, primary_evaluation, similarity_candidates, detected_conflicts).
        """
        if norm.norm_status in (NormalizationStatus.FAILED, NormalizationStatus.REJECTED):
            ev = MatchEvaluationRecord(
                workspace_id=obs.workspace_id,
                raw_obs_id=obs.raw_obs_id,
                match_strategy=MatchStrategy.EXACT_KEY,
                match_category=MatchCategory.UNRESOLVED,
                rules_applied=["normalization_required"],
                normalizer_version=norm.normalizer_version,
                confidence_score=0.0,
                reason=norm.error_reason or "Normalization failed; raw observation preserved safely.",
            )
            return None, ev, [], []

        same_ws = [
            e for e in existing_entities
            if (e.workspace_id == obs.workspace_id or not config.enforce_workspace_isolation)
            and e.status == "active"
        ]

        # 1. Exact canonical key match or active canonical alias match
        if config.enable_exact_matching:
            alias_target_id = aliases_map.get(norm.canonical_key)
            for ent in same_ws:
                if ent.canonical_key == norm.canonical_key or (alias_target_id and ent.canonical_id == alias_target_id):
                    if norm.norm_status == NormalizationStatus.AMBIGUOUS:
                        ev = MatchEvaluationRecord(
                            workspace_id=obs.workspace_id,
                            raw_obs_id=obs.raw_obs_id,
                            candidate_canonical_id=ent.canonical_id,
                            match_strategy=MatchStrategy.EXACT_KEY,
                            match_category=MatchCategory.PROBABLE_MATCH,
                            compared_fields=["canonical_key"],
                            matching_fields=["canonical_key"],
                            rules_applied=["exact_key_ambiguous_guard"],
                            normalizer_version=norm.normalizer_version,
                            confidence_score=min(0.80, norm.norm_confidence),
                            reason="Matched key under ambiguous normalization; held for review.",
                        )
                        return None, ev, [(ent, 0.80, ["canonical_key"], [])], []

                    # Verify no critical conflict even on matching alias/key
                    conflicts = cls._detect_conflicts(obs, norm, ent)
                    if conflicts:
                        ev = MatchEvaluationRecord(
                            workspace_id=obs.workspace_id,
                            raw_obs_id=obs.raw_obs_id,
                            candidate_canonical_id=ent.canonical_id,
                            match_strategy=MatchStrategy.EXACT_KEY,
                            match_category=MatchCategory.CONFLICTING_MATCH,
                            compared_fields=list(norm.distinguishing_attrs.keys()),
                            differing_fields=[c.conflicting_field for c in conflicts],
                            rules_applied=["critical_attribute_conflict_guard"],
                            normalizer_version=norm.normalizer_version,
                            confidence_score=0.40,
                            reason=f"Key collision with conflicting attributes: {', '.join(c.conflicting_field for c in conflicts)}.",
                        )
                        return None, ev, [], conflicts

                    ev = MatchEvaluationRecord(
                        workspace_id=obs.workspace_id,
                        raw_obs_id=obs.raw_obs_id,
                        candidate_canonical_id=ent.canonical_id,
                        match_strategy=MatchStrategy.EXACT_KEY,
                        match_category=MatchCategory.EXACT_IDENTITY_MATCH,
                        compared_fields=["canonical_key"] + sorted(norm.distinguishing_attrs.keys()),
                        matching_fields=["canonical_key"] + sorted(norm.distinguishing_attrs.keys()),
                        rules_applied=["exact_canonical_key_v43"],
                        normalizer_version=norm.normalizer_version,
                        confidence_score=1.0,
                        reason=f"Exact canonical identity key '{norm.canonical_key}' matched.",
                    )
                    return ent, ev, [], []

        # 2. Structured & source-aware matching (only same entity_type or compatible host pair!)
        if config.enable_structured_matching:
            for ent in same_ws:
                if ent.entity_type != obs.entity_type and not (
                    config.enable_source_aware_matching
                    and ent.entity_type in (DedupEntityType.HOSTNAME, DedupEntityType.FQDN, DedupEntityType.SUBDOMAIN)
                    and obs.entity_type in (DedupEntityType.HOSTNAME, DedupEntityType.FQDN, DedupEntityType.SUBDOMAIN)
                ):
                    continue
                ent_attrs = ent.normalized_attributes or {}
                d_fields = cls.CRITICAL_CONFLICT_FIELDS.get(obs.entity_type, ())
                if d_fields:
                    matching = [f for f in d_fields if norm.distinguishing_attrs.get(f) is not None and norm.distinguishing_attrs.get(f) == ent_attrs.get(f)]
                    differing = [f for f in d_fields if norm.distinguishing_attrs.get(f) is not None and ent_attrs.get(f) is not None and norm.distinguishing_attrs.get(f) != ent_attrs.get(f)]
                    missing = [f for f in d_fields if norm.distinguishing_attrs.get(f) is None or ent_attrs.get(f) is None]
                    if matching and not differing and not missing and len(matching) == len(d_fields):
                        conf = 0.94
                        ev = MatchEvaluationRecord(
                            workspace_id=obs.workspace_id,
                            raw_obs_id=obs.raw_obs_id,
                            candidate_canonical_id=ent.canonical_id,
                            match_strategy=MatchStrategy.STRUCTURED,
                            match_category=MatchCategory.STRONG_STRUCTURED_MATCH,
                            compared_fields=list(d_fields),
                            matching_fields=matching,
                            rules_applied=["all_distinguishing_fields_agree"],
                            normalizer_version=norm.normalizer_version,
                            confidence_score=conf,
                            reason=f"All {len(matching)} distinguishing attributes match cleanly.",
                        )
                        return ent, ev, [], []
                    elif matching and differing and ent.canonical_value == norm.normalized_value:
                        conflicts = cls._detect_conflicts(obs, norm, ent)
                        if conflicts:
                            ev = MatchEvaluationRecord(
                                workspace_id=obs.workspace_id,
                                raw_obs_id=obs.raw_obs_id,
                                candidate_canonical_id=ent.canonical_id,
                                match_strategy=MatchStrategy.STRUCTURED,
                                match_category=MatchCategory.CONFLICTING_MATCH,
                                compared_fields=list(d_fields),
                                matching_fields=matching,
                                differing_fields=differing,
                                missing_fields=missing,
                                rules_applied=["prevent_partial_attribute_merge"],
                                normalizer_version=norm.normalizer_version,
                                confidence_score=0.35,
                                reason=f"Matched label/value but differed on {', '.join(differing)}.",
                            )
                            return None, ev, [], conflicts

        # 3. Content-hash & lexical similarity candidates (NEVER auto-merged; surfaced cleanly!)
        candidates: List[Tuple[CanonicalEntityRecord, float, List[str], List[str]]] = []
        pool = [e for e in same_ws if e.entity_type == obs.entity_type]

        if config.enable_content_hash_matching and norm.content_hash:
            for ent in pool:
                if ent.normalized_attributes.get("content_hash") == norm.content_hash and ent.canonical_key != norm.canonical_key:
                    candidates.append((ent, 0.82, ["content_hash"], ["canonical_key"]))

        if config.enable_similarity_candidates and norm.normalized_value:
            n_val = norm.normalized_value.lower()
            prefix = n_val[:3]
            for ent in pool:
                e_val = ent.canonical_value.lower()
                if e_val == n_val:
                    continue
                if len(n_val) >= 6 and len(e_val) >= 6 and prefix != e_val[:3] and e_val[-4:] != n_val[-4:]:
                    continue
                sim = trigram_similarity(n_val, e_val)
                if sim >= config.similarity_threshold:
                    candidates.append((ent, sim, ["lexical_trigrams"], ["canonical_value"]))

        if candidates:
            top_ent, top_score, m_fields, diff_fields = sorted(candidates, key=lambda x: x[1], reverse=True)[0]
            cat = MatchCategory.PROBABLE_MATCH if top_score >= 0.82 else MatchCategory.WEAK_SIMILARITY
            ev = MatchEvaluationRecord(
                workspace_id=obs.workspace_id,
                raw_obs_id=obs.raw_obs_id,
                candidate_canonical_id=top_ent.canonical_id,
                match_strategy=MatchStrategy.CONTENT_HASH if "content_hash" in m_fields else MatchStrategy.SIMILARITY,
                match_category=cat,
                compared_fields=m_fields + diff_fields,
                matching_fields=m_fields,
                differing_fields=diff_fields,
                rules_applied=["candidate_never_automerge"],
                normalizer_version=norm.normalizer_version,
                confidence_score=top_score,
                reason=f"Potential duplicate candidate vs '{top_ent.canonical_id}' (score={top_score}); held for evidence/review.",
            )
            return None, ev, candidates, []

        ev = MatchEvaluationRecord(
            workspace_id=obs.workspace_id,
            raw_obs_id=obs.raw_obs_id,
            match_strategy=MatchStrategy.EXACT_KEY,
            match_category=MatchCategory.NO_MATCH_NEW_ENTITY,
            compared_fields=["canonical_key"],
            rules_applied=["create_new_canonical_entity"],
            normalizer_version=norm.normalizer_version,
            confidence_score=norm.norm_confidence,
            reason="No duplicate canonical entity found; registering new canonical identity.",
        )
        return None, ev, [], []

    @classmethod
    def _detect_conflicts(
        cls,
        obs: RawObservationRecord,
        norm: NormalizedRepresentation,
        ent: CanonicalEntityRecord,
    ) -> List[IdentityConflictRecord]:
        conflicts: List[IdentityConflictRecord] = []
        fields = cls.CRITICAL_CONFLICT_FIELDS.get(obs.entity_type, ())
        ent_attrs = ent.normalized_attributes or {}
        for f in fields:
            v_new = norm.distinguishing_attrs.get(f)
            v_old = ent_attrs.get(f)
            if v_new is not None and v_old is not None and str(v_new) != str(v_old):
                conflicts.append(
                    IdentityConflictRecord(
                        workspace_id=obs.workspace_id,
                        entity_type=obs.entity_type,
                        canonical_id=ent.canonical_id,
                        raw_obs_id_a=obs.raw_obs_id,
                        raw_obs_id_b=ent.canonical_id,
                        conflicting_field=f,
                        value_a=str(v_new),
                        value_b=str(v_old),
                        source_a=obs.source_tool,
                        source_b=str(ent_attrs.get("_primary_source") or "canonical_record"),
                        explanation=f"Field '{f}' disagrees between new observation ({v_new}) and canonical entity ({v_old}).",
                    )
                )
        return conflicts
