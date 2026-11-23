"""ReconX Stage 27 — Temporal Observation & Timeline Aggregation Processor.

Aggregates individual historical records into coherent temporal resource summaries,
computing observation ranges, status drift, MIME type changes, and capture sequences.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional

from reconx.core.archive.models import (
    ArchiveSourceId,
    HistoricalObservation,
    HistoricalRecord,
    HistoricalUrlSummary,
)
from reconx.core.archive.params import QueryParameterAnalyzer


class TemporalProcessor:
    """Processes historical capture records into temporal URL intelligence summaries."""

    @classmethod
    def aggregate_records(
        cls,
        records: List[HistoricalRecord],
        param_analyzer: Optional[QueryParameterAnalyzer] = None,
    ) -> List[HistoricalUrlSummary]:
        """Group and aggregate individual historical captures into chronological URL summaries."""
        if not records:
            return []

        analyzer = param_analyzer or QueryParameterAnalyzer(redact_values=True)
        grouped: Dict[str, List[HistoricalRecord]] = {}

        # Group by canonical hash
        for r in records:
            if r.canonical_hash not in grouped:
                grouped[r.canonical_hash] = []
            grouped[r.canonical_hash].append(r)

        summaries: List[HistoricalUrlSummary] = []

        for can_hash, rec_list in grouped.items():
            # Sort records chronologically (fall back to min datetime if missing)
            epoch_min = datetime(1970, 1, 1, tzinfo=timezone.utc)
            sorted_recs = sorted(rec_list, key=lambda x: x.capture_timestamp or epoch_min)

            rep = sorted_recs[0]
            first_seen = sorted_recs[0].capture_timestamp or epoch_min
            last_seen = sorted_recs[-1].capture_timestamp or epoch_min

            sources: List[ArchiveSourceId] = []
            status_seq: List[int] = []
            mime_seq: List[str] = []
            digest_seq: List[str] = []
            observations: List[HistoricalObservation] = []
            distinct_captures_set = set()
            is_redirect = False

            for r in sorted_recs:
                if r.source_id not in sources:
                    sources.append(r.source_id)

                if r.http_status is not None:
                    status_seq.append(r.http_status)
                    if r.http_status in (301, 302, 303, 307, 308):
                        is_redirect = True

                if r.mime_type and r.mime_type not in mime_seq:
                    mime_seq.append(r.mime_type)

                if r.content_digest and r.content_digest not in digest_seq:
                    digest_seq.append(r.content_digest)

                if r.raw_timestamp_str:
                    distinct_captures_set.add(r.raw_timestamp_str)

                observations.append(HistoricalObservation(
                    timestamp=r.capture_timestamp or epoch_min,
                    raw_timestamp=r.raw_timestamp_str or "",
                    source_id=r.source_id,
                    http_status=r.http_status,
                    mime_type=r.mime_type,
                    content_digest=r.content_digest,
                    content_length=r.content_length,
                ))

            # Process query parameters
            q_params = analyzer.process_query_string(rep.query_string, rep.path)

            summaries.append(HistoricalUrlSummary(
                normalized_url=rep.normalized_url,
                canonical_hash=can_hash,
                hostname=rep.hostname,
                path=rep.path,
                first_observed=first_seen,
                last_observed=last_seen,
                total_observations=len(sorted_recs),
                distinct_captures=len(distinct_captures_set) or len(sorted_recs),
                sources_observed=sources,
                resource_category=rep.resource_category,
                status_sequence=status_seq,
                mime_sequence=mime_seq,
                digest_sequence=digest_seq,
                query_parameters=q_params,
                observations=observations,
                is_redirect=is_redirect,
            ))

        return summaries
