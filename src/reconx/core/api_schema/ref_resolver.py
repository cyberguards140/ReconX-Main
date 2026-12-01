"""
ReconX Stage 35 — Bounded Internal $ref JSON Pointer Resolver.

Resolves local JSON Pointers (#/components/..., #/definitions/..., #/$defs/...)
safely with explicit cycle detection, maximum recursion depth, expansion budget limits,
and strict prohibition on automatic fetching of external remote/file $refs.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote

from reconx.core.api_schema.models import (
    NormalizedRefRecord,
    RefKind,
    RefResolutionStatus,
)


def classify_ref_kind(raw_ref: str) -> RefKind:
    ref = str(raw_ref or "").strip()
    if not ref:
        return RefKind.INVALID
    if ref == "#" or ref.startswith("#/"):
        return RefKind.INTERNAL
    if ref.startswith("#"):
        return RefKind.FRAGMENT_ONLY
    low = ref.lower()
    if low.startswith("http://") or low.startswith("https://"):
        return RefKind.EXTERNAL_HTTP
    if "://" in low:
        return RefKind.INVALID
    return RefKind.EXTERNAL_FILE


def resolve_json_pointer(root: Any, pointer: str) -> Tuple[bool, Any, str]:
    """
    Resolve an RFC 6901 JSON Pointer inside `root`.
    Returns: (found, resolved_object, error_message)
    """
    if pointer == "#" or pointer == "":
        return True, root, ""
    if not pointer.startswith("#/"):
        return False, None, f"Unsupported non-pointer fragment '{pointer}'"

    tokens = pointer[2:].split("/")
    cur = root
    for raw_tok in tokens:
        tok = unquote(raw_tok).replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict):
            if tok not in cur:
                return False, None, f"Missing pointer segment '{tok}' in '{pointer}'"
            cur = cur[tok]
        elif isinstance(cur, list):
            try:
                idx = int(tok)
                if idx < 0 or idx >= len(cur):
                    return False, None, f"Array index {idx} out of bounds in '{pointer}'"
                cur = cur[idx]
            except ValueError:
                return False, None, f"Non-integer list index '{tok}' in '{pointer}'"
        else:
            return False, None, f"Cannot traverse scalar at '{tok}' in '{pointer}'"
    return True, cur, ""


class BoundedRefResolver:
    """Safely catalogs and resolves internal $ref pointers without remote auto-fetch."""

    def __init__(self, max_depth: int = 16, max_expansions: int = 5000):
        self.max_depth = max_depth
        self.max_expansions = max_expansions

    def analyze_document_refs(
        self,
        doc: Dict[str, Any],
        *,
        resolve_internal: bool = True,
    ) -> Tuple[List[NormalizedRefRecord], Dict[str, int]]:
        """
        Traverse specification tree to catalog all `$ref` entries, verify internal pointers,
        flag cycles/depth limits, and preserve external refs without fetching them.
        Returns (ref_records, component_hit_counts).
        """
        records: List[NormalizedRefRecord] = []
        component_hits: Dict[str, int] = {}
        expansions = 0

        def _walk(node: Any, source_ptr: str, chain: Tuple[str, ...], depth: int) -> None:
            nonlocal expansions
            if isinstance(node, dict):
                if "$ref" in node and isinstance(node["$ref"], str):
                    raw_ref = node["$ref"].strip()
                    kind = classify_ref_kind(raw_ref)
                    if kind in (RefKind.EXTERNAL_HTTP, RefKind.EXTERNAL_FILE):
                        records.append(
                            NormalizedRefRecord(
                                source_pointer=source_ptr,
                                raw_ref=raw_ref,
                                ref_kind=kind,
                                resolution_status=RefResolutionStatus.UNRESOLVED_EXTERNAL_BLOCKED,
                                target_pointer=raw_ref,
                                detail="External $ref preserved as unresolved (automatic remote/file fetch disabled).",
                            )
                        )
                    elif kind in (RefKind.INVALID, RefKind.FRAGMENT_ONLY):
                        records.append(
                            NormalizedRefRecord(
                                source_pointer=source_ptr,
                                raw_ref=raw_ref,
                                ref_kind=kind,
                                resolution_status=RefResolutionStatus.INVALID_POINTER,
                                detail=f"Invalid or unsupported $ref format '{raw_ref}'.",
                            )
                        )
                    elif not resolve_internal:
                        records.append(
                            NormalizedRefRecord(
                                source_pointer=source_ptr,
                                raw_ref=raw_ref,
                                ref_kind=RefKind.INTERNAL,
                                resolution_status=RefResolutionStatus.UNRESOLVED_MISSING,
                                target_pointer=raw_ref,
                                detail="Internal $ref resolution explicitly disabled.",
                            )
                        )
                    else:
                        if expansions >= self.max_expansions:
                            records.append(
                                NormalizedRefRecord(
                                    source_pointer=source_ptr,
                                    raw_ref=raw_ref,
                                    ref_kind=kind,
                                    resolution_status=RefResolutionStatus.NODE_LIMIT_EXCEEDED,
                                    target_pointer=raw_ref,
                                    detail=f"Max $ref expansion budget ({self.max_expansions}) exceeded.",
                                )
                            )
                            return
                        if depth >= self.max_depth:
                            records.append(
                                NormalizedRefRecord(
                                    source_pointer=source_ptr,
                                    raw_ref=raw_ref,
                                    ref_kind=kind,
                                    resolution_status=RefResolutionStatus.DEPTH_EXCEEDED,
                                    target_pointer=raw_ref,
                                    detail=f"Max $ref chain depth ({self.max_depth}) exceeded.",
                                )
                            )
                            return
                        if raw_ref in chain:
                            records.append(
                                NormalizedRefRecord(
                                    source_pointer=source_ptr,
                                    raw_ref=raw_ref,
                                    ref_kind=kind,
                                    resolution_status=RefResolutionStatus.CIRCULAR,
                                    target_pointer=raw_ref,
                                    detail=f"Circular $ref cycle detected: {' -> '.join(chain)} -> {raw_ref}",
                                )
                            )
                            return

                        found, target_obj, err = resolve_json_pointer(doc, raw_ref)
                        expansions += 1
                        if not found:
                            records.append(
                                NormalizedRefRecord(
                                    source_pointer=source_ptr,
                                    raw_ref=raw_ref,
                                    ref_kind=kind,
                                    resolution_status=RefResolutionStatus.UNRESOLVED_MISSING,
                                    target_pointer=raw_ref,
                                    detail=err,
                                )
                            )
                        else:
                            comp_name = raw_ref.split("/")[-1] if "/" in raw_ref else raw_ref
                            component_hits[raw_ref] = component_hits.get(raw_ref, 0) + 1
                            records.append(
                                NormalizedRefRecord(
                                    source_pointer=source_ptr,
                                    raw_ref=raw_ref,
                                    ref_kind=kind,
                                    resolution_status=RefResolutionStatus.RESOLVED,
                                    target_pointer=raw_ref,
                                    target_component_name=comp_name,
                                )
                            )
                            # Traverse inside resolved target ONLY once per unique chain to catch transitive cycles/missing refs
                            _walk(target_obj, raw_ref, chain + (raw_ref,), depth + 1)

                for k, v in node.items():
                    if k == "$ref":
                        continue
                    escaped = str(k).replace("~", "~0").replace("/", "~1")
                    _walk(v, f"{source_ptr}/{escaped}", chain, depth)
            elif isinstance(node, list):
                for idx, item in enumerate(node):
                    _walk(item, f"{source_ptr}/{idx}", chain, depth)

        _walk(doc, "#", tuple(), 0)
        return records, component_hits

    def resolve_object(
        self,
        doc: Dict[str, Any],
        obj: Any,
        *,
        resolve_internal: bool = True,
        depth: int = 0,
        chain: Tuple[str, ...] = tuple(),
    ) -> Tuple[Any, Optional[str]]:
        """
        Safely shallow-or-boundedly resolve a $ref dict for inspection (schema/parameter/response),
        merging sibling keys while preserving unresolved `$ref` on external/cycle/missing targets.
        Returns: (resolved_obj, resolved_ref_pointer_if_any)
        """
        if not resolve_internal or not isinstance(obj, dict) or "$ref" not in obj:
            return obj, None

        raw_ref = str(obj.get("$ref", "")).strip()
        if classify_ref_kind(raw_ref) != RefKind.INTERNAL:
            return obj, raw_ref

        if depth >= self.max_depth or raw_ref in chain:
            return obj, raw_ref

        found, target, _ = resolve_json_pointer(doc, raw_ref)
        if not found or not isinstance(target, dict):
            return obj, raw_ref

        merged = dict(target)
        for k, v in obj.items():
            if k != "$ref":
                merged[k] = v

        # Follow nested $ref if target itself is a thin pointer wrapper
        if "$ref" in merged:
            resolved, _ = self.resolve_object(
                doc, merged, resolve_internal=True, depth=depth + 1, chain=chain + (raw_ref,)
            )
            return resolved, raw_ref

        return merged, raw_ref
