"""
ReconX Stage 9 — Advanced Domain Discovery & Domain Intelligence Expansion.
Centralized package providing PSL normalization, RFC validation, multi-probe wildcard DNS detection,
evidence-based classification, RDAP/WHOIS intelligence, wordlists, and graph correlation.
"""

from reconx.core.domain.active import ActiveDomainDiscovery, active_discovery
from reconx.core.domain.classifier import DomainClassifier, domain_classifier
from reconx.core.domain.models import (
    DomainCategory,
    DomainClassificationResult,
    DomainInfo,
    DomainIntelligenceSnapshot,
    DomainRelationshipRecord,
    DomainValidationResult,
    RegistrationInfo,
    SourceConfidence,
    SourceRecord,
    ValidationStatus,
    WildcardDetectionResult,
    WildcardStatus,
)
from reconx.core.domain.normalizer import DomainNormalizer, domain_normalizer
from reconx.core.domain.passive import PassiveDomainDiscovery, passive_discovery
from reconx.core.domain.registration import (
    RegistrationIntelligence,
    registration_intelligence,
)
from reconx.core.domain.service import (
    DomainIntelligenceService,
    domain_intel_service,
)
from reconx.core.domain.validator import DomainValidationEngine, domain_validator
from reconx.core.domain.wildcard import WildcardDetector, wildcard_detector
from reconx.core.domain.wordlists import WordlistManager, wordlist_manager

__all__ = [
    # Models & Enums
    "DomainCategory",
    "ValidationStatus",
    "WildcardStatus",
    "SourceConfidence",
    "DomainInfo",
    "DomainValidationResult",
    "WildcardDetectionResult",
    "DomainClassificationResult",
    "RegistrationInfo",
    "SourceRecord",
    "DomainRelationshipRecord",
    "DomainIntelligenceSnapshot",
    # Engines & Singletons
    "DomainNormalizer",
    "domain_normalizer",
    "DomainValidationEngine",
    "domain_validator",
    "WildcardDetector",
    "wildcard_detector",
    "DomainClassifier",
    "domain_classifier",
    "RegistrationIntelligence",
    "registration_intelligence",
    "WordlistManager",
    "wordlist_manager",
    "PassiveDomainDiscovery",
    "passive_discovery",
    "ActiveDomainDiscovery",
    "active_discovery",
    "DomainIntelligenceService",
    "domain_intel_service",
]
