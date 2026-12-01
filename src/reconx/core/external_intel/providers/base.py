"""
ReconX Stage 40 — Provider-Agnostic External Adapter Contract (`BaseExternalProviderAdapter`).

Enforces strict separation between provider wire formats and normalized ReconX models:
- Never executes unsupported query types.
- Validates all outbound HTTPS endpoints via SSRF allowlist before request building.
- Masks authentication secrets before provenance/log generation.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import base64
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

from reconx.core.external_intel.models import (
    AuthScheme,
    ExternalIntelResult,
    ProviderCapabilitySpec,
    ProviderProfile,
    QueryType,
)
from reconx.core.external_intel.security import validate_outbound_provider_url


@dataclass
class ProviderHttpRequest:
    method: str
    url: str
    headers: Dict[str, str] = field(default_factory=dict)
    json_body: Optional[Dict[str, Any]] = None
    data_body: Optional[Dict[str, str]] = None


class BaseExternalProviderAdapter(ABC):
    """Canonical base class for all Stage 40 external intelligence adapters."""

    profile: ProviderProfile

    @abstractmethod
    def build_request(
        self,
        query_type: QueryType,
        identifier: str,
        *,
        secret_fields: Optional[Dict[str, str]] = None,
        page: int = 1,
        page_size: int = 50,
        config_overrides: Optional[Dict[str, Any]] = None,
    ) -> ProviderHttpRequest:
        """Construct a validated, SSRF-checked HTTPS request descriptor."""

    def build_health_request(
        self,
        *,
        secret_fields: Optional[Dict[str, str]] = None,
    ) -> Optional[ProviderHttpRequest]:
        """Return lightweight documented health-check request descriptor if supported."""
        return None

    def supports(self, query_type: QueryType) -> bool:
        return query_type in self.profile.supported_query_types

    def get_capability(self, query_type: QueryType) -> Optional[ProviderCapabilitySpec]:
        for cap in self.profile.capabilities:
            if cap.query_type == query_type:
                return cap
        return None

    def validate_configuration(self, secret_fields: Optional[Dict[str, str]]) -> Tuple[bool, Optional[str]]:
        if self.profile.suitability.value == "not_suitable":
            return False, f"Provider '{self.profile.provider_id}' is marked not suitable ({self.profile.limitations})."
        if self.profile.requires_credentials:
            if not secret_fields:
                return False, f"Missing required credentials for '{self.profile.provider_id}'."
            for req_key in self.profile.credential_fields:
                if not (secret_fields.get(req_key) or "").strip():
                    return False, f"Missing credential field '{req_key}' for '{self.profile.provider_id}'."
        return True, None

    def parse_response(self, raw_body: str, status_code: int) -> Any:
        """Safely decode JSON/text response; raise ValueError cleanly on malformed payloads."""
        if status_code >= 400:
            raise ValueError(f"HTTP {status_code} from {self.profile.provider_id}")
        text = (raw_body or "").strip()
        if not text:
            return {}
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            # Some endpoints like HackerTarget return CSV lines; adapters may override
            raise ValueError(f"Malformed JSON payload from {self.profile.provider_id}: {exc.msg}") from exc

    @abstractmethod
    def normalize_results(
        self,
        parsed_payload: Any,
        *,
        query_type: QueryType,
        query_identifier: str,
        session_id: str,
        max_results: int = 100,
    ) -> List[ExternalIntelResult]:
        """Convert parsed provider payload strictly into canonical `ExternalIntelResult` records."""

    def extract_next_cursor(self, parsed_payload: Any, current_page: int) -> Optional[int]:
        if isinstance(parsed_payload, dict) and parsed_payload.get("has_more"):
            return current_page + 1
        return None

    def _safe_url(self, url: str) -> str:
        return validate_outbound_provider_url(url, self.profile.allowed_hosts)

    @staticmethod
    def _basic_auth_header(username: str, password: str = "") -> str:
        token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
        return f"Basic {token}"

    @staticmethod
    def _build_query_url(base: str, params: Dict[str, Any]) -> str:
        clean = {k: v for k, v in params.items() if v is not None and v != ""}
        return f"{base}?{urlencode(clean)}" if clean else base

    def _make_result(
        self,
        *,
        session_id: str,
        query_type: QueryType,
        query_identifier: str,
        normalized_entity: str,
        attributes: Dict[str, Any],
        original_ref: Optional[str] = None,
        conf_raw: Optional[str] = None,
        conf_sem: Optional[str] = None,
        source_url: Optional[str] = None,
        observed_at: Optional[datetime] = None,
    ) -> ExternalIntelResult:
        return ExternalIntelResult(
            session_id=session_id,
            provider_id=self.profile.provider_id,
            provider_name=self.profile.display_name,
            api_version=self.profile.api_version,
            query_type=query_type,
            query_identifier=query_identifier,
            data_category=self.profile.primary_category,
            normalized_entity=normalized_entity,
            original_entity_ref=original_ref or normalized_entity,
            attributes=attributes,
            provider_confidence_raw=conf_raw,
            provider_confidence_semantics=conf_sem,
            source_url=source_url,
            observed_at=observed_at,
            retrieved_at=datetime.now(timezone.utc),
            limitations=self.profile.limitations,
        )
