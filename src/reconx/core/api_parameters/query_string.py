"""
ReconX Stage 36 — Dedicated Query-String & URL Normalization Intelligence Engine.

Extracts query parameters cleanly preserving repeated/duplicate keys, ordering,
empty values, `&`/`;` separators, array (`items[]`) and nested (`filter[name]`,
`filter.name`) key notations, percent-decoding policies, Unicode normalization,
and mandatory sensitive-value redaction without mutating original source URLs.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple
import unicodedata
from urllib.parse import unquote, unquote_plus, urlsplit

from reconx.core.api_parameters.catalogue import classify_semantic_category
from reconx.core.api_parameters.models import (
    CaseComparisonPolicy,
    DuplicateHandlingPolicy,
    ParameterConfig,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterOccurrence,
    ParameterRecord,
    ParameterRequiredness,
    ParameterStructuralType,
    QueryDecodingPolicy,
    QueryStringStructure,
    UnicodeNormalizationPolicy,
)
from reconx.core.api_parameters.security import (
    classify_sensitivity,
    redact_parameter_value,
    redact_url_query_values,
    sanitize_param_name,
)


_ARRAY_BRACKET_RE = re.compile(r"^([^\[\]]+)\[\]$")
_NESTED_BRACKET_RE = re.compile(r"^([^\[\]]+)((?:\[[^\[\]]*\])+)$")
_DOT_NESTED_RE = re.compile(r"^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+$")


def decode_key_component(raw_key: str, decoding_policy: QueryDecodingPolicy, unicode_policy: UnicodeNormalizationPolicy) -> str:
    if decoding_policy == QueryDecodingPolicy.RAW_PRESERVE:
        decoded = raw_key
    elif decoding_policy == QueryDecodingPolicy.STRICT_SINGLE_PASS:
        decoded = unquote(raw_key, errors="replace")
    else:
        decoded = unquote_plus(raw_key, errors="replace")

    if unicode_policy == UnicodeNormalizationPolicy.NFC:
        decoded = unicodedata.normalize("NFC", decoded)
    elif unicode_policy == UnicodeNormalizationPolicy.NFKC:
        decoded = unicodedata.normalize("NFKC", decoded)
    return decoded


def normalize_key_for_comparison(decoded_name: str, case_policy: CaseComparisonPolicy) -> str:
    clean, _ = sanitize_param_name(decoded_name)
    if case_policy == CaseComparisonPolicy.CASE_INSENSITIVE_KEY:
        return clean.lower()
    return clean


def detect_notation_and_structural_path(
    decoded_name: str,
    *,
    enable_array: bool = True,
    enable_nested: bool = True,
) -> Tuple[str, str]:
    """
    Detect query notation (`plain`, `array_brackets`, `bracket_nested`, `dot_nested`)
    and return `(notation_style, structural_path)` without collapsing identities.
    """
    if enable_array and _ARRAY_BRACKET_RE.match(decoded_name):
        base = decoded_name[:-2]
        return "array_brackets", f"{base}[]"
    if enable_nested:
        m = _NESTED_BRACKET_RE.match(decoded_name)
        if m:
            root = m.group(1)
            brackets = re.findall(r"\[([^\[\]]*)\]", m.group(2))
            path_parts = [root] + [("[]" if b == "" else b) for b in brackets]
            return "bracket_nested", ".".join(path_parts).replace(".[]", "[]")
        if _DOT_NESTED_RE.match(decoded_name):
            return "dot_nested", decoded_name
    return "plain", decoded_name


def extract_path_parameters_from_url(
    url_or_path: str,
    *,
    application: str,
    host: str,
    http_method: str,
    source_stage: str,
    evidence_type: ParameterEvidenceType,
    config: ParameterConfig,
    endpoint_id: Optional[str] = None,
) -> Tuple[List[ParameterRecord], List[ParameterOccurrence]]:
    """Extract explicit `{id}`, `:id`, `<id>`, `${id}` path placeholders from a URL/path."""
    path_str = urlsplit(url_or_path).path if "://" in url_or_path else url_or_path.split("?")[0]
    path_str = path_str or "/"
    matches = re.finditer(r"/\{([A-Za-z0-9_.\-]+)\}|/:([A-Za-z0-9_\-]+)|/<([A-Za-z0-9_\-]+)>|/\$\{([A-Za-z0-9_.\-]+)\}", path_str)
    records: List[ParameterRecord] = []
    occs: List[ParameterOccurrence] = []

    for idx, m in enumerate(matches):
        raw_name = m.group(1) or m.group(2) or m.group(3) or m.group(4) or ""
        clean_name, _ = sanitize_param_name(raw_name)
        if not clean_name:
            continue
        norm_name = normalize_key_for_comparison(clean_name, config.case_comparison_policy)
        sens, sens_reasons = (
            classify_sensitivity(clean_name, structural_path=clean_name, custom_sensitive_names=config.custom_sensitive_names)
            if config.enable_sensitivity_classification
            else (classify_sensitivity("")[0], [])
        )
        sem_cat, _ = classify_semantic_category(norm_name, location="PATH")
        occ = ParameterOccurrence(
            source_stage=source_stage,
            source_type=evidence_type,
            source_location=redact_url_query_values(url_or_path),
            original_encoded_name=clean_name,
            decoded_name=clean_name,
            has_empty_value=False,
            occurrence_index=idx,
            confidence=0.88,
        )
        rec = ParameterRecord(
            application=application,
            host=host,
            endpoint_id=endpoint_id,
            endpoint_path=path_str,
            http_method=http_method.upper(),
            original_name=clean_name,
            normalized_name=norm_name,
            structural_path=clean_name,
            location=ParameterLocation.PATH,
            original_location="path",
            structural_type=ParameterStructuralType.STRING,
            requiredness=ParameterRequiredness.INFERRED_REQUIRED,
            evidence_types=[evidence_type],
            primary_evidence=evidence_type,
            confidence=0.88,
            sensitivity_label=sens,
            sensitivity_reasons=sens_reasons,
            semantic_category=sem_cat,
            occurrence_count=1,
            is_redacted=True,
            occurrences=[occ],
        )
        records.append(rec)
        occs.append(occ)
    return records, occs


class QueryStringAnalyzer:
    """Dedicated query-string parser honoring decoding, casing, duplication, notation & redaction."""

    def analyze_url(
        self,
        url: str,
        *,
        application: str = "default",
        host: Optional[str] = None,
        http_method: str = "GET",
        source_stage: str = "manual",
        evidence_type: ParameterEvidenceType = ParameterEvidenceType.EXPLICITLY_PRESENT_IN_URL,
        associated_page: Optional[str] = None,
        endpoint_id: Optional[str] = None,
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[List[ParameterRecord], List[QueryStringStructure]]:
        cfg = config or ParameterConfig()
        if cfg.enable_query_string_extraction is False:
            return [], []

        parts = urlsplit(url.strip())
        resolved_host = (host or parts.hostname or application or "unknown").lower()
        endpoint_path = parts.path or "/"
        raw_query = parts.query
        if not raw_query:
            return [], []

        redacted_url = redact_url_query_values(url.strip())
        # Split on `&` and `;` while tracking exact separator used per key-value pair
        tokens = re.split(r"(&|;)", raw_query)
        pair_items: List[Tuple[str, str]] = []
        current_sep = "&" if "&" in raw_query else ";"
        for tok in tokens:
            if tok in ("&", ";"):
                current_sep = tok
            elif tok != "":
                pair_items.append((tok, current_sep))
        pair_items = pair_items[: cfg.max_occurrences_per_document]

        # Count occurrences per raw/normalized key in this URL to detect repeated keys cleanly
        parsed_entries: List[Tuple[int, str, str, Optional[str], bool, str]] = []
        key_counts: Dict[str, int] = {}

        for idx, (pair, pair_sep) in enumerate(pair_items):
            if "=" in pair:
                raw_k, raw_v = pair.split("=", 1)
                empty_val = raw_v == ""
            else:
                raw_k, raw_v = pair, ""
                empty_val = True

            decoded_k = decode_key_component(raw_k, cfg.query_decoding_policy, cfg.unicode_normalization_policy)
            decoded_k, _ = sanitize_param_name(decoded_k)
            if not decoded_k:
                continue
            comp_key = normalize_key_for_comparison(decoded_k, cfg.case_comparison_policy)
            key_counts[comp_key] = key_counts.get(comp_key, 0) + 1
            decoded_v = decode_key_component(raw_v, cfg.query_decoding_policy, cfg.unicode_normalization_policy) if not empty_val else None
            parsed_entries.append((idx, raw_k, decoded_k, decoded_v, empty_val, pair_sep))

        records_by_key: Dict[str, ParameterRecord] = {}
        qs_structures: List[QueryStringStructure] = []

        for idx, raw_k, decoded_k, decoded_v, empty_val, pair_sep in parsed_entries:
            comp_key = normalize_key_for_comparison(decoded_k, cfg.case_comparison_policy)
            notation, struct_path = detect_notation_and_structural_path(
                decoded_k,
                enable_array=cfg.enable_array_notation is not False,
                enable_nested=cfg.enable_nested_key_notation is not False,
            )
            sens, sens_reasons = (
                classify_sensitivity(decoded_k, structural_path=struct_path, custom_sensitive_names=cfg.custom_sensitive_names)
                if cfg.enable_sensitivity_classification is not False
                else (classify_sensitivity("")[0], [])
            )
            val_summary, is_red = redact_parameter_value(decoded_k, decoded_v, sensitivity=sens, always_redact_values=True)
            sem_cat, _ = classify_semantic_category(comp_key, location="QUERY")

            # Infer type strictly conservatively only as INFERRED or UNKNOWN (never claim documented requiredness from URL presence!)
            inferred_type = ParameterStructuralType.ARRAY if notation == "array_brackets" else ParameterStructuralType.UNKNOWN
            occ = ParameterOccurrence(
                source_stage=source_stage,
                source_type=evidence_type,
                source_location=redacted_url,
                expression_context=f"query[{notation}]:{raw_k}",
                original_encoded_name=raw_k,
                decoded_name=decoded_k,
                has_empty_value=empty_val,
                occurrence_index=idx,
                value_redacted_summary=val_summary,
                confidence=0.85,
            )

            qs_struct = QueryStringStructure(
                endpoint_path=endpoint_path,
                source_url_redacted=redacted_url,
                raw_encoded_key=raw_k,
                normalized_key=comp_key,
                notation_style=notation,
                separator_used=pair_sep,
                occurrence_position=idx,
                duplicate_count=key_counts[comp_key],
                has_empty_value=empty_val,
                associated_page=associated_page,
            )
            qs_structures.append(qs_struct)

            # Group occurrences per distinct key vs keep duplicate awareness
            group_key = (
                f"{comp_key}::{struct_path.lower()}"
                if cfg.case_comparison_policy == CaseComparisonPolicy.CASE_INSENSITIVE_KEY
                else f"{decoded_k}::{struct_path}"
            )
            if group_key not in records_by_key:
                records_by_key[group_key] = ParameterRecord(
                    application=application,
                    host=resolved_host,
                    endpoint_id=endpoint_id,
                    endpoint_path=endpoint_path,
                    http_method=http_method.upper(),
                    original_name=decoded_k,
                    normalized_name=comp_key,
                    structural_path=struct_path,
                    location=ParameterLocation.QUERY,
                    original_location="query",
                    structural_type=inferred_type,
                    requiredness=ParameterRequiredness.UNKNOWN,  # Never infer requiredness merely from URL presence
                    evidence_types=[evidence_type],
                    primary_evidence=evidence_type,
                    confidence=0.85,
                    sensitivity_label=sens,
                    sensitivity_reasons=sens_reasons,
                    semantic_category=sem_cat,
                    occurrence_count=1,
                    is_redacted=True,
                    occurrences=[occ],
                )
            else:
                existing = records_by_key[group_key]
                existing.occurrence_count += 1
                if cfg.duplicate_handling_policy != DuplicateHandlingPolicy.DEDUP_IDENTICAL:
                    existing.occurrences.append(occ)
                elif not any(o.original_encoded_name == occ.original_encoded_name and o.has_empty_value == occ.has_empty_value for o in existing.occurrences):
                    existing.occurrences.append(occ)

        return list(records_by_key.values())[: cfg.max_parameters_per_endpoint], qs_structures
