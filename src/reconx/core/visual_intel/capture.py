"""
ReconX Stage 48 — Controlled Headless Chromium Capture Engine & DOM Metadata Extractor.

Enforces:
- Scope + anti-SSRF validation BEFORE fetch AND across every redirect hop (`max_redirects`)
- Isolated ephemeral `--user-data-dir` (wiped after capture; zero cookie reuse across targets)
- Strictly non-interactive public rendering (never submits forms, clicks login buttons, or uses creds)
- Verified Chromium flags only (`--headless=new`, `--window-size`, `--force-device-scale-factor`,
  `--virtual-time-budget`, `--hide-scrollbars`, `--user-agent`, `--proxy-server`, `--screenshot`, `--dump-dom`)
- Cancellation callbacks, per-target / per-execution capture budgets & offline HTML/PNG fixture ingestion
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import httpx
from PIL import Image, ImageDraw

from reconx.core.visual_intel.models import (
    CaptureMode,
    CaptureStatus,
    VisualArtifact,
    VisualCaptureRecord,
    VisualIntelConfig,
)
from reconx.core.visual_intel.security import (
    VisualScopeAndSsrfGuard,
    VisualScopeViolationError,
    VisualSsrfBlockedError,
    redact_visual_text,
    sanitize_workspace_id,
)
from reconx.core.visual_intel.storage import VisualArtifactStore

SUPPORTED_CHROMIUM_FLAGS = (
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--hide-scrollbars",
    "--no-first-run",
    "--disable-background-networking",
    "--disable-extensions",
    "--disable-default-apps",
    "--window-size",
    "--force-device-scale-factor",
    "--virtual-time-budget",
    "--user-agent",
    "--proxy-server",
    "--user-data-dir",
    "--screenshot",
    "--dump-dom",
)


def detect_chromium_candidates() -> Dict[str, Any]:
    """Probe Chromium/Chrome candidates in order, skipping broken/non-launchable paths (e.g. broken Snap stubs)."""
    import os

    ordered_names: list[str] = []
    env_bin = os.getenv("RECONX_CHROMIUM_PATH", "").strip()
    if env_bin:
        ordered_names.append(env_bin)
    ordered_names.extend(["google-chrome", "chromium", "chromium-browser"])

    seen: set[str] = set()
    skipped: list[Dict[str, str]] = []
    for cand in ordered_names:
        if os.path.isabs(cand):
            paths = [cand]
        else:
            found = shutil.which(cand)
            paths = [found] if found else []
            # Also check standard system locations if PATH hit fails later
            for std in (f"/usr/bin/{cand}", f"/usr/local/bin/{cand}"):
                if std not in paths and os.path.exists(std):
                    paths.append(std)
        for path in paths:
            if not path or path in seen:
                continue
            seen.add(path)
            if not os.path.isfile(path):
                skipped.append({"path": path, "reason": "not a regular file"})
                continue
            if not os.access(path, os.X_OK):
                skipped.append({"path": path, "reason": "not executable"})
                continue
            try:
                proc = subprocess.run(
                    [path, "--version"],
                    text=True,
                    capture_output=True,
                    timeout=5,
                )
            except Exception as exc:
                skipped.append({"path": path, "reason": f"launch probe failed: {exc}"})
                continue
            out = ((proc.stdout or "") + " " + (proc.stderr or "")).strip()
            if proc.returncode != 0 or not out:
                skipped.append({"path": path, "reason": f"--version exited {proc.returncode}: {out[:160] or 'empty output'}"})
                continue
            return {
                "selected_path": path,
                "selected_version": out.splitlines()[0].strip(),
                "skipped": skipped,
            }
    return {"selected_path": None, "selected_version": None, "skipped": skipped}


def detect_chromium_binary() -> Tuple[Optional[str], Optional[str]]:
    info = detect_chromium_candidates()
    return info["selected_path"], info["selected_version"]


def extract_safe_dom_features(html_text: str, page_url: str) -> Dict[str, Any]:
    """Parse structural DOM metadata cleanly without executing any JS or collecting user secrets."""
    if not html_text:
        return {"title": "", "visible_text": "", "meta_description": "", "links_count": 0}
    soup = BeautifulSoup(html_text, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    meta_desc = ""
    md = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    if md and md.get("content"):
        meta_desc = str(md["content"])
    generator = ""
    mg = soup.find("meta", attrs={"name": re.compile(r"^generator$", re.I)})
    if mg and mg.get("content"):
        generator = str(mg["content"])

    for bad in soup(["script", "style", "noscript"]):
        bad.decompose()
    visible_raw = " ".join(soup.get_text(" ", strip=True).split())[:15000]
    visible_clean, _ = redact_visual_text(visible_raw, redact_pii=True)
    title_clean, _ = redact_visual_text(title, redact_pii=True)

    forms = soup.find_all("form")
    pw_inputs = soup.find_all("input", attrs={"type": re.compile(r"^password$", re.I)})
    email_inputs = soup.find_all("input", attrs={"type": re.compile(r"^(email|text)$", re.I)})
    headings = [h.get_text(" ", strip=True)[:120] for h in soup.find_all(["h1", "h2", "h3"])[:12]]
    buttons = [b.get_text(" ", strip=True)[:80] for b in soup.find_all(["button"])[:15]]
    buttons += [str(i.get("value") or "")[:80] for i in soup.find_all("input", attrs={"type": re.compile(r"submit|button", re.I)})[:10]]
    img_alts = [str(im.get("alt") or "")[:120] for im in soup.find_all("img") if im.get("alt")][:15]
    img_srcs = [str(im.get("src") or "")[:200] for im in soup.find_all("img") if im.get("src")][:15]

    return {
        "title": title_clean[:500],
        "meta_description": redact_visual_text(meta_desc, redact_pii=True)[0][:400],
        "generator": generator[:120],
        "headings": [redact_visual_text(h, redact_pii=True)[0] for h in headings if h],
        "buttons": [b for b in buttons if b],
        "forms_count": len(forms),
        "has_password_input": len(pw_inputs) > 0,
        "has_text_input": len(email_inputs) > 0,
        "img_alts": img_alts,
        "img_srcs": img_srcs,
        "links_count": len(soup.find_all("a")),
        "visible_text": visible_clean,
        "page_url": page_url,
    }


def _preflight_validate_redirects(
    url: str,
    *,
    config: VisualIntelConfig,
    target_scope: str,
) -> Tuple[str, Optional[int], Optional[str]]:
    """
    Follow HTTP redirects manually (`follow_redirects=False`) verifying SSRF & scope on EVERY hop
    before Chromium ever navigates! Rejects non-HTML/non-image content-types cleanly.
    """
    current = VisualScopeAndSsrfGuard.validate_url(
        url,
        target_scope=target_scope if config.strict_scope_isolation else None,
        allow_local_harness=config.allow_local_harness,
    )
    hops = 0
    visited = {current}
    headers = {"User-Agent": config.user_agent}
    with httpx.Client(follow_redirects=False, timeout=config.navigation_timeout_seconds) as client:
        while True:
            resp = client.get(current, headers=headers)
            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                if not config.validate_redirects:
                    raise VisualScopeViolationError("Redirects disabled by policy.")
                hops += 1
                if hops > config.max_redirects:
                    raise ValueError(f"Exceeded max_redirects ({config.max_redirects}).")
                nxt = urljoin(current, resp.headers["location"])
                if nxt in visited:
                    raise ValueError("Redirect loop detected and blocked.")
                visited.add(nxt)
                current = VisualScopeAndSsrfGuard.validate_url(
                    nxt,
                    target_scope=target_scope if config.strict_scope_isolation else None,
                    allow_local_harness=config.allow_local_harness,
                )
                continue
            ctype = (resp.headers.get("content-type") or "text/html").split(";")[0].strip().lower()
            if ctype and not (ctype.startswith("text/html") or ctype.startswith("application/xhtml") or ctype.startswith("image/") or ctype == "text/plain"):
                raise ValueError(f"Unsupported content-type '{ctype}' for visual screenshot capture.")
            return current, int(resp.status_code), resp.text if "image/" not in ctype else ""


class ScreenshotCaptureEngine:
    """Safely captures authorized public URLs or local fixture renders via Chromium & Pillow."""

    def __init__(self, artifact_store: VisualArtifactStore) -> None:
        self.artifact_store = artifact_store
        self.chromium_bin, self.chromium_ver = detect_chromium_binary()

    def capture_url(
        self,
        *,
        url: str,
        config: VisualIntelConfig,
        workspace_id: str = "default",
        target_scope: str = "default",
        snapshot_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        canonical_page_id: Optional[str] = None,
        application_id: Optional[str] = None,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> Tuple[VisualCaptureRecord, Optional[VisualArtifact], Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        if cancel_check and cancel_check():
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url,
                capture_status=CaptureStatus.CANCELLED, snapshot_id=snapshot_id, execution_id=execution_id,
                error_message="Capture cancelled before navigation.",
            ), None, {}

        # 1. Strict initial SSRF & Scope Check
        try:
            VisualScopeAndSsrfGuard.validate_url(
                url,
                target_scope=target_scope if config.strict_scope_isolation else None,
                allow_local_harness=config.allow_local_harness,
            )
        except VisualSsrfBlockedError as exc:
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url,
                capture_status=CaptureStatus.BLOCKED_SSRF, snapshot_id=snapshot_id, execution_id=execution_id,
                error_message=str(exc),
            ), None, {}
        except VisualScopeViolationError as exc:
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url,
                capture_status=CaptureStatus.BLOCKED_SCOPE, snapshot_id=snapshot_id, execution_id=execution_id,
                error_message=str(exc),
            ), None, {}

        # 2. Pre-flight safe redirect chain validation
        try:
            final_url, http_status, pre_html = _preflight_validate_redirects(url, config=config, target_scope=target_scope)
        except (VisualSsrfBlockedError, VisualScopeViolationError) as exc:
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url,
                capture_status=CaptureStatus.REDIRECT_BLOCKED, snapshot_id=snapshot_id, execution_id=execution_id,
                error_message=str(exc),
            ), None, {}
        except httpx.TimeoutException as exc:
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url,
                capture_status=CaptureStatus.TIMEOUT, snapshot_id=snapshot_id, execution_id=execution_id,
                error_message=f"Preflight timeout: {exc}",
            ), None, {}
        except Exception as exc:
            status = CaptureStatus.UNSUPPORTED_CONTENT if "content-type" in str(exc).lower() else CaptureStatus.RENDER_ERROR
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url,
                capture_status=status, snapshot_id=snapshot_id, execution_id=execution_id,
                error_message=str(exc),
            ), None, {}

        if not self.chromium_bin or not config.enable_chromium_capture:
            return VisualCaptureRecord(
                workspace_id=ws, target_scope=target_scope, url=url, final_url=final_url,
                http_status=http_status, capture_status=CaptureStatus.RENDER_ERROR,
                snapshot_id=snapshot_id, execution_id=execution_id,
                error_message="Chromium binary unavailable or capture disabled.",
            ), None, extract_safe_dom_features(pre_html or "", final_url)

        # 3. Isolated headless Chromium execution (no cookies/session preserved)
        capture_h = min(config.max_full_page_height, config.viewport_height * 3) if config.full_page else config.viewport_height
        with tempfile.TemporaryDirectory(prefix="reconx_chrome_") as tmpd:
            user_data = Path(tmpd) / "profile"
            user_data.mkdir()
            png_out = Path(tmpd) / "shot.png"
            base_args = [
                self.chromium_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--no-first-run",
                "--disable-background-networking",
                "--disable-extensions",
                "--disable-default-apps",
                f"--user-data-dir={user_data}",
                f"--window-size={config.viewport_width},{capture_h}",
                f"--force-device-scale-factor={config.device_scale_factor}",
                f"--virtual-time-budget={config.virtual_time_budget_ms}",
                f"--user-agent={config.user_agent}",
            ]
            if config.hide_scrollbars:
                base_args.append("--hide-scrollbars")
            if config.proxy_url:
                base_args.append(f"--proxy-server={config.proxy_url}")

            try:
                subprocess.run(
                    base_args + [f"--screenshot={png_out}", final_url],
                    timeout=config.page_load_timeout_seconds,
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if cancel_check and cancel_check():
                    return VisualCaptureRecord(
                        workspace_id=ws, target_scope=target_scope, url=url, final_url=final_url,
                        capture_status=CaptureStatus.CANCELLED, snapshot_id=snapshot_id, execution_id=execution_id,
                    ), None, {}
                if not png_out.exists() or png_out.stat().st_size == 0:
                    raise RuntimeError("Chromium produced empty screenshot.")
                raw_png = png_out.read_bytes()
            except subprocess.TimeoutExpired:
                return VisualCaptureRecord(
                    workspace_id=ws, target_scope=target_scope, url=url, final_url=final_url,
                    http_status=http_status, capture_status=CaptureStatus.TIMEOUT,
                    rendering_engine="chromium_headless", engine_version=self.chromium_ver,
                    snapshot_id=snapshot_id, execution_id=execution_id,
                    error_message=f"Rendering timed out after {config.page_load_timeout_seconds}s.",
                ), None, extract_safe_dom_features(pre_html or "", final_url)
            except Exception as exc:
                return VisualCaptureRecord(
                    workspace_id=ws, target_scope=target_scope, url=url, final_url=final_url,
                    http_status=http_status, capture_status=CaptureStatus.RENDER_ERROR,
                    rendering_engine="chromium_headless", engine_version=self.chromium_ver,
                    snapshot_id=snapshot_id, execution_id=execution_id,
                    error_message=str(exc),
                ), None, extract_safe_dom_features(pre_html or "", final_url)

            # Optional secondary DOM dump only if preflight HTML appears sparse/SPA-empty; never discard captured screenshot
            dom_html = pre_html or ""
            low_pre = dom_html.lower()
            has_rich_dom = len(dom_html) > 80 and ("<title" in low_pre or "<form" in low_pre or "<h1" in low_pre)
            if not has_rich_dom:
                try:
                    dom_out = subprocess.run(
                        base_args + ["--dump-dom", final_url],
                        timeout=config.page_load_timeout_seconds,
                        capture_output=True,
                        text=True,
                    )
                    if dom_out.returncode == 0 and dom_out.stdout:
                        dom_html = dom_out.stdout
                except Exception:
                    pass

        artifact = self.artifact_store.store_image_bytes(
            raw_bytes=raw_png,
            workspace_id=ws,
            target_format=config.screenshot_format,
            quality=config.image_quality,
            max_bytes=config.max_screenshot_bytes,
            storage_quota_mb=config.storage_quota_mb,
            generate_thumbnail=config.enable_thumbnail_generation,
            deduplicate=config.deduplicate_artifact_blobs,
        )
        dom_feats = extract_safe_dom_features(dom_html, final_url)
        rec = VisualCaptureRecord(
            workspace_id=ws,
            target_scope=target_scope,
            canonical_page_id=canonical_page_id,
            application_id=application_id,
            snapshot_id=snapshot_id,
            execution_id=execution_id,
            url=url,
            final_url=final_url,
            artifact_id=artifact.artifact_id,
            capture_status=CaptureStatus.CAPTURED,
            capture_mode=CaptureMode.FULL_PAGE if config.full_page else CaptureMode.VIEWPORT,
            rendering_engine="chromium_headless",
            engine_version=self.chromium_ver,
            viewport_width=config.viewport_width,
            viewport_height=capture_h,
            device_scale_factor=config.device_scale_factor,
            full_page=config.full_page,
            http_status=http_status,
            page_title=dom_feats.get("title"),
            provenance={"engine": "chromium_headless", "version": self.chromium_ver, "redirect_verified": True},
        )
        return rec, artifact, dom_feats

    def ingest_offline_fixture(
        self,
        *,
        url: str,
        image_bytes: Optional[bytes] = None,
        html_content: str = "",
        config: VisualIntelConfig,
        workspace_id: str = "default",
        target_scope: str = "default",
        snapshot_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        canonical_page_id: Optional[str] = None,
        application_id: Optional[str] = None,
        http_status: Optional[int] = 200,
        rendering_engine: str = "offline_fixture",
        engine_version: str = "48.1.0",
    ) -> Tuple[VisualCaptureRecord, VisualArtifact, Dict[str, Any]]:
        """Ingest pre-captured PNG bytes or HTML snapshot deterministically through artifact & DOM pipelines."""
        ws = sanitize_workspace_id(workspace_id)
        if image_bytes is None:
            # Render clean deterministic HTML placeholder PNG via headless Chromium if available, else Pillow fallback
            if self.chromium_bin and html_content and config.enable_chromium_capture:
                with tempfile.TemporaryDirectory(prefix="reconx_fix_") as tmpd:
                    hp = Path(tmpd) / "page.html"
                    hp.write_text(html_content, encoding="utf-8")
                    png_p = Path(tmpd) / "out.png"
                    subprocess.run(
                        [
                            self.chromium_bin, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--hide-scrollbars", f"--window-size={config.viewport_width},{config.viewport_height}",
                            f"--force-device-scale-factor={config.device_scale_factor}",
                            f"--screenshot={png_p}", hp.as_uri(),
                        ],
                        timeout=config.page_load_timeout_seconds,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                    if png_p.exists() and png_p.stat().st_size > 0:
                        image_bytes = png_p.read_bytes()
                        rendering_engine = "chromium_headless"
                        engine_version = self.chromium_ver or engine_version
            if image_bytes is None:
                import io

                im = Image.new("RGB", (config.viewport_width, config.viewport_height), (242, 245, 250))
                dr = ImageDraw.Draw(im)
                dr.rectangle([0, 0, config.viewport_width, 64], fill=(24, 34, 56))
                dr.text((24, 22), f"ReconX Fixture: {url[:64]}", fill=(255, 255, 255))
                buf = io.BytesIO()
                im.save(buf, format="PNG")
                image_bytes = buf.getvalue()

        artifact = self.artifact_store.store_image_bytes(
            raw_bytes=image_bytes,
            workspace_id=ws,
            target_format=config.screenshot_format,
            quality=config.image_quality,
            max_bytes=config.max_screenshot_bytes,
            storage_quota_mb=config.storage_quota_mb,
            generate_thumbnail=config.enable_thumbnail_generation,
            deduplicate=config.deduplicate_artifact_blobs,
        )
        dom_feats = extract_safe_dom_features(html_content, url)
        rec = VisualCaptureRecord(
            workspace_id=ws,
            target_scope=target_scope,
            canonical_page_id=canonical_page_id,
            application_id=application_id,
            snapshot_id=snapshot_id,
            execution_id=execution_id,
            url=url,
            final_url=url,
            artifact_id=artifact.artifact_id,
            capture_status=CaptureStatus.CAPTURED,
            capture_mode=CaptureMode.HTML_RENDER if html_content else CaptureMode.FIXTURE_IMAGE,
            rendering_engine=rendering_engine,
            engine_version=engine_version,
            viewport_width=config.viewport_width,
            viewport_height=config.viewport_height,
            device_scale_factor=config.device_scale_factor,
            full_page=config.full_page,
            http_status=http_status,
            page_title=dom_feats.get("title"),
            provenance={"engine": rendering_engine, "version": engine_version},
        )
        return rec, artifact, dom_feats
