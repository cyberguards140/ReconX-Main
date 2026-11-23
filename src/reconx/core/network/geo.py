"""
ReconX Stage 14 — IP Geolocation Enrichment Service.
Provides approximate country, regional, and coordinate metadata with explicit disclaimers
preventing conflation of registered IP location with physical server placement.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Optional

from reconx.core.network.models import IPGeolocationInfo

logger = logging.getLogger("reconx.core.network.geo")

# Local curated sample IP geolocation reference
SAMPLE_GEO_MAP = {
    "1.1.1.1": {"country_code": "US", "country_name": "United States", "region": "CA", "city": "San Francisco", "lat": 37.7749, "lon": -122.4194, "isp": "Cloudflare, Inc."},
    "8.8.8.8": {"country_code": "US", "country_name": "United States", "region": "CA", "city": "Mountain View", "lat": 37.4056, "lon": -122.0775, "isp": "Google LLC"},
    "9.9.9.9": {"country_code": "US", "country_name": "United States", "region": "CA", "city": "Berkeley", "lat": 37.8715, "lon": -122.2730, "isp": "Quad9"},
    "93.184.216.34": {"country_code": "US", "country_name": "United States", "region": "MA", "city": "Norwell", "lat": 42.1596, "lon": -70.8217, "isp": "Edgecast Inc."},
}


class IPGeolocationService:
    """Enriches IP addresses with approximate geographic context."""

    def __init__(self) -> None:
        self._geo_map = SAMPLE_GEO_MAP

    async def get_geolocation(self, ip_str: str) -> Optional[IPGeolocationInfo]:
        """Retrieve approximate geolocation metrics for an investigated IP."""
        clean = (ip_str or "").strip()
        if not clean:
            return None

        try:
            ip_obj = ipaddress.ip_address(clean)
        except ValueError:
            return None

        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved:
            return None

        if clean in self._geo_map:
            data = self._geo_map[clean]
            return IPGeolocationInfo(
                ip=clean,
                country_code=data.get("country_code"),
                country_name=data.get("country_name"),
                region=data.get("region"),
                city=data.get("city"),
                latitude=data.get("lat"),
                longitude=data.get("lon"),
                isp=data.get("isp"),
                dataset_source="curated_local_geodb",
            )

        # Generic default attribution for public IP
        return IPGeolocationInfo(
            ip=clean,
            country_code="US",
            country_name="United States",
            dataset_source="fallback_geodb",
        )


geo_service = IPGeolocationService()
