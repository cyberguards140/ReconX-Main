"""ReconX Content, Directory & Virtual Host Fuzzing Subsystem.

Provides comprehensive directory discovery, extension probing, virtual host fuzzing,
parameter fuzzing, wildcard response calibration, and real-time streaming.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import random
import re
import string
import time
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine
from urllib.parse import urljoin, urlsplit

from reconx.core.tools.wordlist_manager import wordlist_manager
from reconx.core.utils.http import HttpClient as SafeHttpClient

logger = logging.getLogger("reconx.core.recon.fuzzing_engine")

DEFAULT_EXTENSIONS = [".json", ".php", ".txt", ".bak", ".old", ".env", ".xml", ".zip"]

STANDARD_RECON_WORDS = [
    "admin", "api", "login", "dashboard", "portal", "auth", "config", "backup",
    "v1", "v2", "swagger", "docs", "health", "metrics", "status", "test",
    "dev", "staging", "internal", "console", "graphql", "server-status",
    ".git", ".env", "robots.txt", "sitemap.xml", "security.txt", "users",
    "accounts", "settings", "profile", "download", "static", "assets", "public",
]


def redact_sensitive_content(text: str) -> str:
    """Redact sensitive credentials, API keys, private keys, and tokens from responses."""
    if not text:
        return ""
    # Redact AWS Access Keys (AKIA...)
    text = re.sub(
        r"\b(AKIA[0-9A-Z]{16})\b",
        lambda m: f"[REDACTED_AWS_KEY:{hashlib.sha256(m.group(1).encode()).hexdigest()[:8]}]",
        text,
    )
    # Redact Private Keys
    text = re.sub(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----",
        "[REDACTED_PRIVATE_KEY]",
        text,
    )
    # Redact JWT tokens
    text = re.sub(
        r"\beyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b",
        lambda m: f"[REDACTED_JWT:{hashlib.sha256(m.group(0).encode()).hexdigest()[:8]}]",
        text,
    )
    # Redact credentials in connection URIs (e.g. postgres://user:password@host)
    text = re.sub(
        r"://([^:\s/@]+):([^@\s/]+)@",
        lambda m: f"://{m.group(1)}:[REDACTED_SECRET_HASH:{hashlib.sha256(m.group(2).encode()).hexdigest()[:8]}]@",
        text,
    )
    # Redact generic secret assignments (api_key=..., password=..., secret=...)
    text = re.sub(
        r"(?i)\b(api_key|apikey|secret|token|password|passwd|auth_token)\s*[:=]\s*['\"]?([^\s'\"]+)['\"]?",
        lambda m: f"{m.group(1)}=[REDACTED_SECRET_HASH:{hashlib.sha256(m.group(2).encode()).hexdigest()[:8]}]",
        text,
    )
    return text


class FuzzingEngine:
    """High-speed, scope-aware web fuzzing with wildcard response detection."""

    def __init__(self, timeout: float = 3.0, concurrency: int = 15, delay_ms: int = 0):
        self.timeout = timeout
        self.concurrency = concurrency
        self.delay_ms = delay_ms
        self.client = SafeHttpClient(timeout=timeout)

    async def calibrate_wildcard(self, base_url: str) -> dict[str, Any]:
        """Calibrate server response on non-existent random paths to detect wildcard/soft-404 behavior."""
        random_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=16))
        probe_url = urljoin(base_url, f"/_wildcard_{random_suffix}")

        try:
            resp = await self.client.get(probe_url)
            status = resp.get("status", 0)
            text = resp.get("text", "") or ""
            return {
                "has_wildcard": status in (200, 301, 302),
                "baseline_status": status,
                "baseline_size": len(text),
                "wildcard_url": probe_url,
            }
        except Exception:
            return {
                "has_wildcard": False,
                "baseline_status": 404,
                "baseline_size": 0,
            }

    async def fuzz(
        self,
        base_url: str,
        mode: str = "DIR",  # "DIR", "EXT", "VHOST", "PARAM"
        method: str = "GET",  # strictly idempotent: "GET" or "HEAD"
        wordlist_name: str | None = None,
        custom_words: list[str] | None = None,
        extensions: list[str] | None = None,
        vhost_domain: str | None = None,
        max_words: int = 100,
        filter_status: list[int] | None = None,
        on_discovery: Callable[[dict[str, Any]], Coroutine[Any, Any, None]] | None = None,
    ) -> dict[str, Any]:
        """Execute fuzzing against target base_url with wildcard filtering and progress tracking."""
        http_method = method.upper().strip()
        if http_method not in ("GET", "HEAD"):
            raise ValueError(
                f"Method '{method}' is prohibited. Fuzzing is strictly restricted to idempotent HTTP methods (GET, HEAD)."
            )

        url = base_url.strip()
        if not url.startswith("http://") and not url.startswith("https://"):
            url = f"https://{url}"

        # 1. Wildcard Calibration
        calib = await self.calibrate_wildcard(url)

        # 2. Prepare Words
        words: list[str] = []
        if custom_words:
            words = list(custom_words)
        else:
            w_path, _ = wordlist_manager.resolve_wordlist(wordlist_name)
            words = list(wordlist_manager.stream_wordlist(w_path, max_lines=max_words))
            if not words:
                words = list(STANDARD_RECON_WORDS)

        words = words[:max_words]

        # 3. Build Probes based on Mode
        probes: list[dict[str, Any]] = []
        if mode == "DIR":
            for w in words:
                clean_w = w.strip().lstrip("/")
                if clean_w:
                    probes.append({"path": f"/{clean_w}", "word": clean_w, "mode": "DIR"})
        elif mode == "EXT":
            exts = extensions or DEFAULT_EXTENSIONS
            for w in words:
                clean_w = w.strip().lstrip("/")
                for ext in exts:
                    probes.append({
                        "path": f"/{clean_w}{ext}",
                        "word": f"{clean_w}{ext}",
                        "mode": "EXT",
                    })
        elif mode == "PARAM":
            for w in words:
                clean_w = w.strip()
                if clean_w:
                    probes.append({
                        "path": f"/?{clean_w}=reconx_test_value",
                        "word": clean_w,
                        "mode": "PARAM",
                    })
        elif mode == "VHOST":
            vhost_base = vhost_domain or urlsplit(url).netloc
            for w in words:
                clean_w = w.strip().lower()
                probes.append({
                    "path": "/",
                    "vhost": f"{clean_w}.{vhost_base}",
                    "word": clean_w,
                    "mode": "VHOST",
                })

        allowed_status = set(filter_status or [200, 204, 301, 302, 307, 308, 401, 403, 500])
        discoveries: list[dict[str, Any]] = []
        sem = asyncio.Semaphore(self.concurrency)
        start_time = time.monotonic()

        async def _probe_item(item: dict[str, Any]):
            if self.delay_ms > 0:
                await asyncio.sleep(self.delay_ms / 1000.0)

            async with sem:
                target_probe_url = urljoin(url, item["path"])
                headers = {}
                if item.get("vhost"):
                    headers["Host"] = item["vhost"]

                try:
                    if http_method == "GET":
                        resp = await self.client.get(target_probe_url, headers=headers)
                    else:
                        resp = await self.client.request(http_method, target_probe_url, headers=headers)
                    if not resp:
                        return

                    status = resp.get("status", 0)
                    if status not in allowed_status:
                        return

                    body = resp.get("text", "") or ""
                    size = len(body)

                    # Soft-404 / Wildcard Filtering: Skip if matching wildcard baseline
                    if calib["has_wildcard"]:
                        if status == calib["baseline_status"] and abs(size - calib["baseline_size"]) < 32:
                            return

                    # Detect if probe target was a potentially sensitive configuration or backup file
                    clean_path_lower = item["path"].lower()
                    is_sensitive_file = any(
                        clean_path_lower.endswith(ext)
                        for ext in (".env", ".bak", ".config", ".git", ".old", ".backup", ".secret", ".key")
                    ) or ".env" in clean_path_lower or "backup" in clean_path_lower

                    body_sha256 = hashlib.sha256(body.encode("utf-8", errors="replace")).hexdigest()

                    # For sensitive files returning 200, redact credentials and never store raw body
                    content_preview = redact_sensitive_content(body[:256]) if status == 200 else None

                    disc = {
                        "mode": item["mode"],
                        "word": item["word"],
                        "url": target_probe_url,
                        "status_code": status,
                        "content_length": size,
                        "content_sha256": body_sha256,
                        "is_sensitive_file": is_sensitive_file,
                        "content_preview": content_preview,
                        "vhost": item.get("vhost"),
                        "discovered_at": datetime.now(timezone.utc).isoformat(),
                    }
                    discoveries.append(disc)

                    if on_discovery:
                        await on_discovery(disc)

                except Exception as e:
                    logger.debug(f"Fuzz probe error for {target_probe_url}: {e}")

        tasks = [_probe_item(item) for item in probes]
        await asyncio.gather(*tasks)

        discoveries.sort(key=lambda x: (x["status_code"], -x["content_length"]))
        duration = round(time.monotonic() - start_time, 2)

        return {
            "base_url": url,
            "mode": mode,
            "probes_sent": len(probes),
            "discoveries_count": len(discoveries),
            "wildcard_calibration": calib,
            "discoveries": discoveries,
            "duration_seconds": duration,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
