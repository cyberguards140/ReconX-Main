"""ReconX Stage 33 — WebSocket and EventSource Reference Discovery.

Statically discovers WebSocket (ws://, wss://) and Server-Sent Events (EventSource)
connection targets and protocols without establishing live network connections.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Set
from urllib.parse import urlsplit

from reconx.core.js_endpoints.models import HttpClientType, JsWebSocketReference, WebSocketProtocol


class WebSocketReferenceExtractor:
    """Extracts real-time communication endpoints from JavaScript source."""

    # Matches ws:// or wss:// URLs
    WS_URL_RE = re.compile(r'\b(wss?://[a-zA-Z0-9_\-.:@]+(?:/[a-zA-Z0-9_\-./?&=%#:]*)?)', re.IGNORECASE)

    # Matches new WebSocket(...) and new EventSource(...)
    WS_CONSTRUCTOR_RE = re.compile(
        r'new\s+(?P<type>WebSocket|ReconnectingWebSocket|EventSource)\s*\(\s*(?P<quote>["\'`])(?P<target>[^"\'`\s]+)(?P=quote)',
        re.IGNORECASE,
    )

    @classmethod
    def extract_from_source(
        cls,
        source: str,
        source_script_url: str,
    ) -> List[JsWebSocketReference]:
        """Scan source code for static WebSocket and EventSource constructor references."""
        references: List[JsWebSocketReference] = []
        seen_urls: Set[str] = set()

        # 1. Constructor patterns (new WebSocket / EventSource)
        for m in cls.WS_CONSTRUCTOR_RE.finditer(source):
            ctor_type_str = m.group("type")
            target_url = m.group("target")
            start_pos = m.start()
            line = source.count("\n", 0, start_pos) + 1

            if target_url not in seen_urls:
                seen_urls.add(target_url)
                is_sse = ctor_type_str.lower() == "eventsource"
                protocol = WebSocketProtocol.EVENT_SOURCE if is_sse else (
                    WebSocketProtocol.WSS if target_url.lower().startswith("wss://") else WebSocketProtocol.WS
                )
                ctor_type = HttpClientType.EVENT_SOURCE_CTOR if is_sse else HttpClientType.WEBSOCKET_CTOR
                is_secure = target_url.lower().startswith("wss://") or target_url.lower().startswith("https://")

                references.append(
                    JsWebSocketReference(
                        ws_id=f"ws_{uuid.uuid4().hex[:12]}",
                        url=target_url,
                        protocol=protocol,
                        constructor_type=ctor_type,
                        source_script_url=source_script_url,
                        source_line=line,
                        is_secure=is_secure,
                        confidence=0.98,
                    )
                )

        # 2. Standalone ws:// and wss:// URLs
        for m in cls.WS_URL_RE.finditer(source):
            raw_url = m.group(1)
            if raw_url not in seen_urls:
                seen_urls.add(raw_url)
                start_pos = m.start()
                line = source.count("\n", 0, start_pos) + 1
                is_wss = raw_url.lower().startswith("wss://")

                references.append(
                    JsWebSocketReference(
                        ws_id=f"ws_{uuid.uuid4().hex[:12]}",
                        url=raw_url,
                        protocol=WebSocketProtocol.WSS if is_wss else WebSocketProtocol.WS,
                        constructor_type=HttpClientType.WEBSOCKET_CTOR,
                        source_script_url=source_script_url,
                        source_line=line,
                        is_secure=is_wss,
                        confidence=0.92,
                    )
                )

        return references
