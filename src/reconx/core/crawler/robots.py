"""ReconX Stage 25 — Robots.txt Intelligence Processor.

Safely parses robots.txt directives, extracts user-agent rule groups, crawl-delays,
and declared sitemap references without treating Disallow directives as vulnerabilities.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.crawler.models import RobotsTxtObservation
from reconx.core.crawler.normalizer import UrlNormalizer

logger = logging.getLogger("reconx.core.crawler.robots")


class RobotsProcessor:
    """Safe, standards-compliant robots.txt parser and policy engine."""

    @classmethod
    def parse(cls, content: str, target_url: str, status_code: int = 200) -> RobotsTxtObservation:
        """Parse raw robots.txt file content into structured observation."""
        user_agents: Dict[str, Dict[str, List[str]]] = {}
        sitemaps: List[str] = []
        crawl_delay: Optional[float] = None

        if not content or status_code != 200:
            return RobotsTxtObservation(
                target_url=target_url,
                status_code=status_code,
                user_agents={},
                sitemaps=[],
                crawl_delay=None,
                raw_text=content[:4096] if content else "",
            )

        current_agents: List[str] = []

        for line in content.splitlines():
            line_clean = line.strip()
            # Strip comments
            if "#" in line_clean:
                line_clean = line_clean.split("#", 1)[0].strip()
            if not line_clean:
                continue

            if ":" not in line_clean:
                continue

            directive, val = line_clean.split(":", 1)
            directive = directive.strip().lower()
            val = val.strip()

            if directive == "user-agent":
                agent_name = val.lower()
                if not current_agents:
                    current_agents = [agent_name]
                else:
                    current_agents.append(agent_name)
                for a in current_agents:
                    if a not in user_agents:
                        user_agents[a] = {"allow": [], "disallow": []}

            elif directive in ("allow", "disallow"):
                if not current_agents:
                    current_agents = ["*"]
                    if "*" not in user_agents:
                        user_agents["*"] = {"allow": [], "disallow": []}
                for a in current_agents:
                    user_agents[a][directive].append(val)

            elif directive == "crawl-delay":
                try:
                    crawl_delay = float(val)
                except ValueError:
                    pass

            elif directive == "sitemap":
                normalized_sm = UrlNormalizer.normalize(val, base_url=target_url)
                if normalized_sm and normalized_sm not in sitemaps:
                    sitemaps.append(normalized_sm)

            else:
                # If non-user-agent directive is encountered, reset current agents group on next UA
                pass

        return RobotsTxtObservation(
            target_url=target_url,
            status_code=status_code,
            user_agents=user_agents,
            sitemaps=sitemaps,
            crawl_delay=crawl_delay,
            raw_text=content[:32768],
        )

    @classmethod
    def is_allowed(cls, observation: RobotsTxtObservation, user_agent: str, path: str) -> bool:
        """Check if a specific path is permitted by robots.txt rules."""
        ua_lower = user_agent.lower()
        rules = None

        # Look for specific UA first, fallback to wildcard
        if ua_lower in observation.user_agents:
            rules = observation.user_agents[ua_lower]
        elif "*" in observation.user_agents:
            rules = observation.user_agents["*"]

        if not rules:
            return True

        path_norm = path if path.startswith("/") else f"/{path}"

        # Check Disallow rules
        for dis in rules.get("disallow", []):
            if not dis:
                continue
            if dis == "/" or path_norm.startswith(dis):
                # Check if an explicit Allow rule overrides this Disallow
                for alw in rules.get("allow", []):
                    if alw and path_norm.startswith(alw) and len(alw) >= len(dis):
                        return True
                return False

        return True
