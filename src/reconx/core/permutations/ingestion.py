"""
ReconX Stage 11 — Candidate Ingestion & Intelligence Segregation Service.
Enforces architectural separation between confirmed assets (ingested into Stage 7
intelligence repository) and unvalidated candidates (persisted to AttackSurfaceCandidate).
"""

from __future__ import annotations

import json
import logging
from typing import Sequence

from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.enums import (
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.models import AttackSurfaceCandidate
from reconx.core.intelligence.pipeline import (
    IngestionRequest,
    UnifiedIngestionPipeline,
)
from reconx.core.permutations.models import CandidateStatus, PermutationCandidate

logger = logging.getLogger("reconx.core.permutations.ingestion")


class CandidateIngestionService:
    """Manages segregated persistence of confirmed assets vs unvalidated candidates."""

    async def ingest_candidates(
        self,
        candidates: Sequence[PermutationCandidate],
        project_id: str = "default-project",
        persist_unvalidated: bool = True,
    ) -> dict[str, int]:
        """
        Segregate and persist permutation candidates.
        - RESOLVABLE (non-wildcard) -> UnifiedIngestionPipeline (Asset & AttackSurfaceNode)
        - NON_RESOLVABLE / WILDCARD / GENERATED -> AttackSurfaceCandidate table
        """
        confirmed = [
            c for c in candidates
            if c.validation_status == CandidateStatus.RESOLVABLE and not c.is_wildcard
        ]
        unvalidated = [
            c for c in candidates
            if c not in confirmed
        ]

        confirmed_count = 0
        candidate_table_count = 0

        try:
            async with async_session_factory() as session:
                # 1. Ingest confirmed discoveries into Unified Intelligence Pipeline
                if confirmed:
                    pipeline = UnifiedIngestionPipeline(session)
                    for c in confirmed[:500]:
                        req = IngestionRequest(
                            project_id=project_id,
                            source_tool_id="permutation_engine",
                            raw_value=c.candidate_domain,
                            asset_type=AssetType.SUBDOMAIN,
                            observation_type=ObservationType.GENERIC_OBSERVATION,
                            observed_value=c.candidate_domain,
                            attributes={
                                "subdomain_label": c.subdomain_label,
                                "root_domain": c.root_domain,
                                "source_seed": c.source_hostname,
                                "rule_id": c.rule_id,
                                "rule_category": c.rule_category.value,
                                "score": c.score,
                                "score_rationale": c.score_rationale,
                                "ips": c.resolved_ips,
                                "dns_records": c.dns_records,
                                "is_wildcard": c.is_wildcard,
                            },
                            confidence=ConfidenceLevel.CONFIRMED,
                            confidence_score=c.score,
                            related_to=[
                                {
                                    "target_type": AssetType.DOMAIN,
                                    "target_value": c.root_domain,
                                    "relationship_type": RelationshipType.SUBDOMAIN_OF,
                                }
                            ],
                        )
                        await pipeline.ingest_single(req)
                        confirmed_count += 1

                # 2. Persist unvalidated / wildcard / speculative candidates to AttackSurfaceCandidate
                if persist_unvalidated and unvalidated:
                    for c in unvalidated[:500]:
                        status_str = (
                            "WILDCARD"
                            if c.is_wildcard
                            else ("UNRESOLVED" if c.validation_status == CandidateStatus.NON_RESOLVABLE else "CANDIDATE")
                        )
                        candidate_record = AttackSurfaceCandidate(
                            project_id=project_id,
                            tenant_id="default-tenant",
                            candidate_type="PERMUTATION",
                            title=c.candidate_domain,
                            status=status_str,
                            severity="INFO",
                            confidence=c.score,
                            correlation_json=json.dumps(
                                {
                                    "subdomain_label": c.subdomain_label,
                                    "root_domain": c.root_domain,
                                    "source_hostname": c.source_hostname,
                                    "rule_id": c.rule_id,
                                    "rule_category": c.rule_category.value,
                                    "score_rationale": c.score_rationale,
                                    "validation_status": c.validation_status.value,
                                    "is_wildcard": c.is_wildcard,
                                    "dns_records": c.dns_records,
                                    "resolved_ips": c.resolved_ips,
                                }
                            ),
                        )
                        session.add(candidate_record)
                        candidate_table_count += 1

                await session.commit()
                logger.info(
                    f"Ingestion complete: {confirmed_count} confirmed assets persisted to Stage 7 intelligence, "
                    f"{candidate_table_count} speculative candidates persisted to AttackSurfaceCandidate table."
                )

        except Exception as exc:
            logger.warning(f"Error persisting permutation candidate records: {exc}")

        return {
            "confirmed_ingested": confirmed_count,
            "unvalidated_persisted": candidate_table_count,
        }


# Global singleton instance
candidate_ingestion_service = CandidateIngestionService()
