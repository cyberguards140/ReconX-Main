"""ReconX Stage 27 — Historical URL Discovery & Web Archive Intelligence Subsystem."""

from reconx.core.archive.classifier import HistoricalResourceClassifier
from reconx.core.archive.comparison import HistoricalComparisonEngine
from reconx.core.archive.graph import HistoricalGraphAdapter
from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveDiscoverySession,
    ArchiveSourceId,
    ArchiveSourceMetadata,
    HistoricalComparisonResult,
    HistoricalObservation,
    HistoricalQueryParameter,
    HistoricalRecord,
    HistoricalResourceCategory,
    HistoricalUrlSummary,
    QueryMatchType,
    SourceHealthStatus,
    TemporalComparisonReport,
    TemporalComparisonStatus,
)
from reconx.core.archive.normalizer import ArchiveUrlNormalizer
from reconx.core.archive.params import QueryParameterAnalyzer
from reconx.core.archive.service import HistoricalIntelligenceService, archive_service
from reconx.core.archive.temporal import TemporalProcessor

__all__ = [
    "ArchiveDiscoveryConfig",
    "ArchiveDiscoverySession",
    "ArchiveSourceId",
    "ArchiveSourceMetadata",
    "HistoricalComparisonEngine",
    "HistoricalComparisonResult",
    "HistoricalGraphAdapter",
    "HistoricalIntelligenceService",
    "HistoricalObservation",
    "HistoricalQueryParameter",
    "HistoricalRecord",
    "HistoricalResourceCategory",
    "HistoricalResourceClassifier",
    "HistoricalUrlSummary",
    "ArchiveUrlNormalizer",
    "QueryMatchType",
    "QueryParameterAnalyzer",
    "SourceHealthStatus",
    "TemporalComparisonReport",
    "TemporalComparisonStatus",
    "TemporalProcessor",
    "archive_service",
]
