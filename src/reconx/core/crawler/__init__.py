"""ReconX Stage 25 — Advanced Web Crawling & Resource Mapping Subsystem."""

from reconx.core.crawler.models import (
    CrawlComparison,
    CrawlConfig,
    CrawlSession,
    CrawlStrategy,
    DiscoveredResource,
    FormField,
    FormMetadata,
    FrontierItem,
    FrontierStatus,
    LinkObservation,
    LinkType,
    QueryHandlingPolicy,
    ResourceCategory,
    RobotsTxtObservation,
    ScopeDecision,
    ScopeRuleType,
    SitemapObservation,
    SitemapUrl,
)
from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.crawler.extractor import HtmlLinkExtractor
from reconx.core.crawler.forms import FormMetadataExtractor
from reconx.core.crawler.classifier import ResourceClassifier
from reconx.core.crawler.robots import RobotsProcessor
from reconx.core.crawler.sitemap import SitemapProcessor
from reconx.core.crawler.frontier import UrlFrontier
from reconx.core.crawler.dedup import ResourceRelationshipMapper, UrlDeduplicator
from reconx.core.crawler.history import CrawlHistoryEngine
from reconx.core.crawler.engine import CrawlerEngine
from reconx.core.crawler.service import CrawlService, crawl_service

__all__ = [
    "CrawlComparison",
    "CrawlConfig",
    "CrawlSession",
    "CrawlStrategy",
    "DiscoveredResource",
    "FormField",
    "FormMetadata",
    "FrontierItem",
    "FrontierStatus",
    "LinkObservation",
    "LinkType",
    "QueryHandlingPolicy",
    "ResourceCategory",
    "RobotsTxtObservation",
    "ScopeDecision",
    "ScopeRuleType",
    "SitemapObservation",
    "SitemapUrl",
    "UrlNormalizer",
    "ScopeValidator",
    "HtmlLinkExtractor",
    "FormMetadataExtractor",
    "ResourceClassifier",
    "RobotsProcessor",
    "SitemapProcessor",
    "UrlFrontier",
    "UrlDeduplicator",
    "ResourceRelationshipMapper",
    "CrawlHistoryEngine",
    "CrawlerEngine",
    "CrawlService",
    "crawl_service",
]
