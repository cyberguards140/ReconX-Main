"""ReconX Stage 28 — Content Discovery Execution Adapters.

Provides execution adapters for Native Python Async Prober, Gobuster, and FFUF,
normalizing command execution, output streaming, and response classification.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
import tempfile
import uuid
from typing import Any, Dict, List, Optional
import httpx

from reconx.core.content.classifier import ContentResponseClassifier
from reconx.core.content.fingerprint import ResponseFingerprinter
from reconx.core.content.models import (
    ContentCandidate,
    ContentDiscoveryConfig,
    ContentObservation,
    ContentResourceCategory,
    HttpResponseClassification,
    ResponseFingerprint,
)
from reconx.core.content.wildcard import WildcardDetector

logger = logging.getLogger("reconx.core.content.adapters")


class NativeContentDiscoveryAdapter:
    """Async HTTP content discovery prober with built-in rate-limiting and baseline validation."""

    @classmethod
    async def execute_discovery(
        cls,
        config: ContentDiscoveryConfig,
        candidates: List[ContentCandidate],
        client: httpx.AsyncClient,
        baseline_fp: Optional[ResponseFingerprint] = None,
        is_wildcard_active: bool = False,
    ) -> List[ContentObservation]:
        """Probes generated candidates concurrently within semaphore limits."""
        base_url = config.target if config.target.startswith(("http://", "https://")) else f"https://{config.target}"
        base_clean = base_url.rstrip("/")
        parsed_host = httpx.URL(base_clean).host

        sem = asyncio.Semaphore(config.concurrency)
        observations: List[ContentObservation] = []

        allowed_status_set = set()
        for s in config.status_codes.split(","):
            s_clean = s.strip()
            if "-" in s_clean:
                parts = s_clean.split("-")
                allowed_status_set.update(range(int(parts[0]), int(parts[1]) + 1))
            elif s_clean.isdigit():
                allowed_status_set.add(int(s_clean))

        filter_status_set = set()
        for s in config.filter_codes.split(","):
            s_clean = s.strip()
            if s_clean.isdigit():
                filter_status_set.add(int(s_clean))

        async def probe_candidate(cand: ContentCandidate) -> Optional[ContentObservation]:
            target_url = f"{base_clean}{cand.path}"
            async with sem:
                if config.rate_limit > 0:
                    await asyncio.sleep(1.0 / config.rate_limit)

                try:
                    resp = await client.request(
                        method=config.http_method,
                        url=target_url,
                        follow_redirects=config.follow_redirects,
                        timeout=config.timeout,
                    )
                except Exception as exc:
                    logger.debug(f"Candidate request failed for {target_url}: {exc}")
                    return None

                status = resp.status_code
                if status in filter_status_set and status not in allowed_status_set:
                    return None

                headers_dict = dict(resp.headers)
                body = resp.content
                fp = ResponseFingerprinter.compute_fingerprint(status, headers_dict, body)

                # Check soft-404 / wildcard similarity
                is_soft = False
                is_wc = False
                if baseline_fp and status == 200:
                    sim = ResponseFingerprinter.calculate_similarity(fp, baseline_fp)
                    if sim >= 0.85:
                        if is_wildcard_active:
                            is_wc = True
                        else:
                            is_soft = True

                classification = ContentResponseClassifier.classify_response(
                    status_code=status,
                    path=cand.path,
                    content_length=len(body),
                    content_type=fp.content_type,
                    is_soft_404=is_soft,
                    is_wildcard=is_wc,
                    body_text=resp.text[:2048] if resp.text else "",
                )

                category = ContentResponseClassifier.categorize_resource(
                    path=cand.path,
                    mime_type=fp.content_type,
                    http_status=status,
                )

                chain = [str(r.url) for r in resp.history] if hasattr(resp, "history") else []
                final_u = str(resp.url) if resp.url else target_url

                return ContentObservation(
                    observation_id=f"obs_{uuid.uuid4().hex[:12]}",
                    session_id="",
                    requested_url=target_url,
                    normalized_url=target_url,
                    path=cand.path,
                    hostname=parsed_host,
                    http_method=config.http_method,
                    status_code=status,
                    response_headers=headers_dict,
                    content_type=fp.content_type,
                    content_length=len(body),
                    response_duration_ms=resp.elapsed.total_seconds() * 1000 if hasattr(resp, "elapsed") else 0.0,
                    redirect_chain=chain,
                    final_url=final_u,
                    response_fingerprint=fp,
                    classification=classification,
                    resource_category=category,
                    discovery_mode=cand.discovery_mode,
                    wordlist_name=cand.source_wordlist,
                    is_soft_404=is_soft,
                    is_wildcard=is_wc,
                )

        tasks = [probe_candidate(c) for c in candidates]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for res in results:
            if isinstance(res, ContentObservation):
                observations.append(res)

        return observations


class GobusterContentDiscoveryAdapter:
    """Invokes installed Gobuster binary (`gobuster dir`) and parses discoveries."""

    @classmethod
    async def execute_gobuster(
        cls,
        config: ContentDiscoveryConfig,
        wordlist_path: str,
    ) -> List[ContentObservation]:
        """Run Gobuster in directory mode and collect discoveries."""
        binary = shutil.which("gobuster")
        if not binary:
            logger.warning("Gobuster binary not found in PATH; falling back to native adapter.")
            return []

        base_url = config.target if config.target.startswith(("http://", "https://")) else f"https://{config.target}"
        parsed_host = httpx.URL(base_url).host

        with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".json") as tmp_out:
            tmp_path = tmp_out.name

        cmd = [
            binary,
            "dir",
            "-u", base_url,
            "-w", wordlist_path,
            "-t", str(config.concurrency),
            "--timeout", f"{int(config.timeout)}s",
            "-o", tmp_path,
            "-q",
            "-z",
        ]

        if config.custom_extensions:
            cmd.extend(["-x", ",".join(config.custom_extensions)])
        if config.status_codes:
            cmd.extend(["-s", config.status_codes])
        if config.follow_redirects:
            cmd.append("-r")
        if config.allow_private:
            cmd.append("-k")

        observations: List[ContentObservation] = []
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=config.timeout * 15)

            if os.path.exists(tmp_path):
                with open(tmp_path, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        line_str = line.strip()
                        if not line_str or line_str.startswith("=") or line_str.startswith("["):
                            continue
                        # Format typically: /admin (Status: 200) [Size: 1234]
                        parts = line_str.split()
                        if parts:
                            p = parts[0]
                            st = 200
                            for item in parts:
                                if "Status:" in item:
                                    try:
                                        st = int(parts[parts.index(item) + 1].rstrip(")"))
                                    except Exception:
                                        pass
                            norm_url = f"{base_url.rstrip('/')}{p}"
                            cat = ContentResponseClassifier.categorize_resource(p, http_status=st)
                            cls_res = ContentResponseClassifier.classify_response(st, p, 0, "")

                            observations.append(
                                ContentObservation(
                                    observation_id=f"obs_{uuid.uuid4().hex[:12]}",
                                    session_id="",
                                    requested_url=norm_url,
                                    normalized_url=norm_url,
                                    path=p,
                                    hostname=parsed_host,
                                    status_code=st,
                                    classification=cls_res,
                                    resource_category=cat,
                                    wordlist_name=wordlist_path,
                                )
                            )
        except Exception as exc:
            logger.error(f"Gobuster execution failed: {exc}")
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

        return observations
