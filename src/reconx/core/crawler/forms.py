"""ReconX Stage 25 — Form & Application Structure Metadata Extractor.

Collects HTML form schemas, actions, input controls, and structures for reconnaissance
without submitting forms, interacting with auth flows, or injecting payloads.
"""

from __future__ import annotations

import logging
import uuid
from typing import List, Optional
from bs4 import BeautifulSoup

from reconx.core.crawler.models import FormField, FormMetadata
from reconx.core.crawler.normalizer import UrlNormalizer

logger = logging.getLogger("reconx.core.crawler.forms")


class FormMetadataExtractor:
    """Safe HTML form structure collector."""

    @classmethod
    def extract_forms(cls, html_content: str, page_url: str) -> List[FormMetadata]:
        """Extract form structures and input definitions from HTML.
        
        Args:
            html_content: Raw response HTML string.
            page_url: URL of the web page hosting the forms.
            
        Returns:
            List of FormMetadata objects.
        """
        if not html_content or not html_content.strip():
            return []

        try:
            soup = BeautifulSoup(html_content, "lxml")
        except Exception:
            try:
                soup = BeautifulSoup(html_content, "html.parser")
            except Exception as e:
                logger.debug(f"Failed to parse HTML for form extraction: {e}")
                return []

        forms: List[FormMetadata] = []

        for idx, form_tag in enumerate(soup.find_all("form")):
            raw_action = form_tag.get("action", "") or ""
            normalized_action = UrlNormalizer.normalize(raw_action, base_url=page_url) or page_url
            method = (form_tag.get("method") or "GET").upper().strip()

            form_name = form_tag.get("name") or form_tag.get("id") or f"form_{idx + 1}"
            form_id = f"form_{uuid.uuid4().hex[:12]}"

            inputs: List[FormField] = []
            has_hidden = False
            has_file = False

            # Inspect <input> tags
            for inp in form_tag.find_all("input"):
                name = inp.get("name") or inp.get("id") or ""
                if not name:
                    continue
                inp_type = (inp.get("type") or "text").lower().strip()
                is_required = inp.has_attr("required")
                has_val = bool(inp.get("value"))

                if inp_type == "hidden":
                    has_hidden = True
                elif inp_type == "file":
                    has_file = True

                inputs.append(FormField(
                    name=name,
                    field_type=inp_type,
                    required=is_required,
                    has_value=has_val,
                    id=inp.get("id"),
                ))

            # Inspect <select> tags
            selects: List[str] = []
            for sel in form_tag.find_all("select"):
                sel_name = sel.get("name") or sel.get("id")
                if sel_name:
                    selects.append(sel_name)

            # Inspect <textarea> tags
            textareas: List[str] = []
            for ta in form_tag.find_all("textarea"):
                ta_name = ta.get("name") or ta.get("id")
                if ta_name:
                    textareas.append(ta_name)

            # Inspect <button> tags
            button_types: List[str] = []
            for btn in form_tag.find_all(["button", "input"]):
                if btn.name == "button":
                    b_type = (btn.get("type") or "submit").lower().strip()
                    button_types.append(b_type)
                elif btn.name == "input" and btn.get("type") in ("submit", "button", "reset", "image"):
                    button_types.append(btn.get("type").lower().strip())

            forms.append(FormMetadata(
                form_id=form_id,
                name=form_name,
                action=raw_action,
                normalized_action=normalized_action,
                method=method,
                inputs=inputs,
                selects=selects,
                textareas=textareas,
                button_types=button_types,
                has_hidden=has_hidden,
                has_file=has_file,
                associated_page_url=page_url,
            ))

        return forms
