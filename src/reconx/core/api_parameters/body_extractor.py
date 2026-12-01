"""
ReconX Stage 36 — Hierarchical Request-Body, Response-Body & Nested Schema Parameter Intelligence.

Walks JSON/OpenAPI/Swagger/JSON-Schema bodies recursively with depth bounds, `$ref` cycle
prevention, and composition expansion (`allOf`, `oneOf`, `anyOf`, `additionalProperties`)
preserving complete parent-child paths such as `user.profile.email` or `items[].sku`.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Set, Tuple

import defusedxml.ElementTree as DefusedET

from reconx.core.api_parameters.catalogue import classify_semantic_category
from reconx.core.api_parameters.models import (
    BodyPropertyRecord,
    ParameterConfig,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterOccurrence,
    ParameterRecord,
    ParameterRequiredness,
    ParameterStructuralType,
)
from reconx.core.api_parameters.security import (
    classify_sensitivity,
    redact_parameter_value,
    sanitize_param_name,
)
from reconx.core.api_schema.ref_resolver import BoundedRefResolver


def map_structural_type(declared_type: Optional[str], declared_format: Optional[str], enum_values: Optional[List[Any]] = None) -> ParameterStructuralType:
    if enum_values:
        return ParameterStructuralType.ENUM
    fmt = (declared_format or "").strip().lower()
    if fmt == "uuid":
        return ParameterStructuralType.UUID
    if fmt == "email":
        return ParameterStructuralType.EMAIL
    if fmt in ("uri", "url", "uri-reference"):
        return ParameterStructuralType.URI_URL
    if fmt == "date":
        return ParameterStructuralType.DATE
    if fmt == "date-time":
        return ParameterStructuralType.DATE_TIME
    if fmt in ("binary", "byte"):
        return ParameterStructuralType.FILE_BINARY

    dt = (declared_type or "").strip().lower().split("|")[0]
    mapping = {
        "string": ParameterStructuralType.STRING,
        "integer": ParameterStructuralType.INTEGER,
        "number": ParameterStructuralType.NUMBER,
        "float": ParameterStructuralType.NUMBER,
        "boolean": ParameterStructuralType.BOOLEAN,
        "array": ParameterStructuralType.ARRAY,
        "object": ParameterStructuralType.OBJECT,
        "file": ParameterStructuralType.FILE_BINARY,
    }
    return mapping.get(dt, ParameterStructuralType.UNKNOWN)


class BodyPropertyExtractor:
    """Extracts hierarchical nested request-body / response-body parameters cleanly."""

    def extract_from_schema_node(
        self,
        *,
        schema_obj: Any,
        root_doc: Dict[str, Any],
        application: str,
        host: str,
        endpoint_path: str,
        http_method: str,
        content_type: str,
        spec_id: Optional[str] = None,
        operation_id: Optional[str] = None,
        schema_version: Optional[str] = None,
        location: ParameterLocation = ParameterLocation.REQUEST_BODY,
        body_required: bool = False,
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[List[ParameterRecord], List[BodyPropertyRecord]]:
        cfg = config or ParameterConfig()
        resolver = BoundedRefResolver(max_depth=cfg.max_structural_path_depth, max_expansions=2000)

        param_records: List[ParameterRecord] = []
        body_props: List[BodyPropertyRecord] = []
        seen_paths: Set[str] = set()

        def _walk(
            node: Any,
            parent_path: str,
            parent_schema_name: Optional[str],
            req_set: Set[str],
            depth: int,
            arr_depth: int,
            comp_origin: str,
            ref_chain: Tuple[str, ...],
        ) -> None:
            if depth > cfg.max_structural_path_depth or len(param_records) >= cfg.max_parameters_per_endpoint:
                return
            if not isinstance(node, dict):
                return

            resolved = node
            if "$ref" in node and isinstance(node["$ref"], str):
                ref_str = node["$ref"]
                if ref_str in ref_chain:
                    return
                res_obj, _ = resolver.resolve_object(root_doc, node, resolve_internal=True, depth=depth, chain=ref_chain)
                if isinstance(res_obj, dict):
                    resolved = res_obj
                    comp_origin = "$ref" if comp_origin == "direct" else comp_origin
                    parent_schema_name = ref_str.split("/")[-1]
                    ref_chain = ref_chain + (ref_str,)

            # Inheritance via required array on current node
            cur_req = set(req_set)
            if isinstance(resolved.get("required"), list):
                cur_req.update(str(r) for r in resolved["required"])

            # 1. Handle composition (`allOf` inherits requiredness; `oneOf`/`anyOf` leaves union optional/branch origin)
            for comp_key in ("allOf", "oneOf", "anyOf"):
                branches = resolved.get(comp_key)
                if isinstance(branches, list):
                    for branch in branches[:30]:
                        _walk(
                            branch,
                            parent_path,
                            parent_schema_name,
                            cur_req if comp_key == "allOf" else set(),
                            depth,
                            arr_depth,
                            comp_key,
                            ref_chain,
                        )

            # 2. Extract properties on object schema
            props = resolved.get("properties")
            if isinstance(props, dict):
                for prop_name_raw, prop_schema in props.items():
                    if len(param_records) >= cfg.max_parameters_per_endpoint:
                        break
                    prop_name, _ = sanitize_param_name(str(prop_name_raw))
                    if not prop_name:
                        continue
                    struct_path = f"{parent_path}.{prop_name}" if parent_path else prop_name
                    p_res = prop_schema
                    p_comp = comp_origin
                    p_parent_schema = parent_schema_name
                    if isinstance(prop_schema, dict) and "$ref" in prop_schema:
                        ref_target = str(prop_schema["$ref"])
                        r_child, _ = resolver.resolve_object(root_doc, prop_schema, resolve_internal=True, depth=depth + 1, chain=ref_chain)
                        if isinstance(r_child, dict):
                            p_res = r_child
                            p_comp = "$ref"
                            p_parent_schema = ref_target.split("/")[-1]

                    raw_t = p_res.get("type") if isinstance(p_res, dict) else None
                    dec_t = "|".join(str(x) for x in raw_t) if isinstance(raw_t, list) else (str(raw_t) if raw_t is not None else None)
                    dec_fmt = str(p_res["format"]) if isinstance(p_res, dict) and p_res.get("format") is not None else None
                    enum_vals = list(p_res.get("enum", []))[:50] if isinstance(p_res, dict) and isinstance(p_res.get("enum"), list) else []
                    is_req = prop_name in cur_req
                    req_enum = (
                        ParameterRequiredness.REQUIRED_BY_INHERITANCE
                        if is_req and comp_origin in ("allOf", "$ref")
                        else (
                            ParameterRequiredness.EXPLICITLY_REQUIRED
                            if is_req
                            else ParameterRequiredness.EXPLICITLY_OPTIONAL
                        )
                    )
                    struct_t = (
                        map_structural_type(dec_t, dec_fmt, enum_vals)
                        if cfg.enable_type_normalization is not False
                        else ParameterStructuralType.UNKNOWN
                    )
                    sens, sens_reasons = classify_sensitivity(
                        prop_name, structural_path=struct_path, custom_sensitive_names=cfg.custom_sensitive_names
                    )
                    raw_ex = p_res.get("default", p_res.get("example")) if isinstance(p_res, dict) else None
                    ex_redacted, _ = redact_parameter_value(prop_name, str(raw_ex) if raw_ex is not None else None, sensitivity=sens)
                    norm_key = prop_name.lower() if cfg.case_comparison_policy.value == "case_insensitive_key" else prop_name
                    sem_cat, _ = classify_semantic_category(norm_key, location=location.value)

                    if struct_path not in seen_paths:
                        seen_paths.add(struct_path)
                        constraints: Dict[str, Any] = {}
                        if isinstance(p_res, dict):
                            for ck in ("minimum", "maximum", "minLength", "maxLength", "pattern", "minItems", "maxItems"):
                                if ck in p_res:
                                    constraints[ck] = p_res[ck]

                        occ = ParameterOccurrence(
                            source_stage="stage35",
                            source_type=ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY,
                            source_location=f"{spec_id or 'spec'}#{operation_id or endpoint_path}",
                            expression_context=f"{content_type}:{struct_path}",
                            original_encoded_name=prop_name,
                            decoded_name=prop_name,
                            value_redacted_summary=ex_redacted,
                            confidence=0.95,
                        )
                        param_records.append(
                            ParameterRecord(
                                application=application,
                                host=host,
                                endpoint_path=endpoint_path,
                                http_method=http_method.upper(),
                                original_name=prop_name,
                                normalized_name=norm_key,
                                structural_path=struct_path,
                                location=location,
                                original_location=content_type,
                                structural_type=struct_t,
                                declared_type=dec_t,
                                declared_format=dec_fmt,
                                requiredness=req_enum,
                                evidence_types=[ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY, ParameterEvidenceType.EXPLICITLY_DOCUMENTED],
                                primary_evidence=ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY,
                                confidence=0.95,
                                sensitivity_label=sens,
                                sensitivity_reasons=sens_reasons,
                                semantic_category=sem_cat,
                                enum_values=enum_vals,
                                constraints=constraints,
                                default_value_redacted=ex_redacted,
                                occurrences=[occ],
                            )
                        )
                        body_props.append(
                            BodyPropertyRecord(
                                spec_id=spec_id,
                                operation_id=operation_id,
                                content_type=content_type,
                                parent_schema=p_parent_schema or parent_schema_name,
                                parent_path=parent_path or None,
                                property_name=prop_name,
                                structural_path=struct_path,
                                array_depth=arr_depth,
                                is_additional_properties=False,
                                composition_origin=p_comp,
                                declared_type=dec_t,
                                declared_format=dec_fmt,
                                requiredness=req_enum,
                                schema_version=schema_version,
                            )
                        )

                    # Recurse into child object / array properties preserving parent-child paths
                    if isinstance(prop_schema, dict):
                        _walk(prop_schema, struct_path, p_parent_schema, set(), depth + 1, arr_depth, "direct", ref_chain)

            # 3. Array items (`items`) -> append `[]` to path while keeping parent link
            items_node = resolved.get("items")
            if isinstance(items_node, dict):
                arr_path = f"{parent_path}[]" if parent_path else "[]"
                _walk(items_node, arr_path, parent_schema_name, set(), depth + 1, arr_depth + 1, comp_origin, ref_chain)

            # 4. additionalProperties if dict schema
            add_props = resolved.get("additionalProperties")
            if isinstance(add_props, dict):
                add_path = f"{parent_path}.<*>" if parent_path else "<*>"
                if add_path not in seen_paths:
                    seen_paths.add(add_path)
                    add_type_raw = str(add_props.get("type")) if add_props.get("type") else "any"
                    add_st = map_structural_type(add_props.get("type"), add_props.get("format"))
                    param_records.append(
                        ParameterRecord(
                            application=application,
                            host=host,
                            endpoint_path=endpoint_path,
                            http_method=http_method.upper(),
                            original_name="<additionalProperties>",
                            normalized_name="<additionalProperties>".lower() if cfg.case_comparison_policy.value == "case_insensitive_key" else "<additionalProperties>",
                            structural_path=add_path,
                            location=location,
                            original_location=content_type,
                            structural_type=add_st,
                            declared_type=add_type_raw,
                            requiredness=ParameterRequiredness.EXPLICITLY_OPTIONAL,
                            evidence_types=[ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY, ParameterEvidenceType.EXPLICITLY_DOCUMENTED],
                            primary_evidence=ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY,
                            confidence=0.85,
                            occurrences=[
                                ParameterOccurrence(
                                    source_stage="stage35",
                                    source_type=ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY,
                                    source_location=f"{spec_id or 'spec'}#{operation_id or endpoint_path}",
                                    expression_context=f"{content_type}:{add_path}",
                                    original_encoded_name="<additionalProperties>",
                                    decoded_name="<additionalProperties>",
                                    confidence=0.85,
                                )
                            ],
                        )
                    )
                    body_props.append(
                        BodyPropertyRecord(
                            spec_id=spec_id,
                            operation_id=operation_id,
                            content_type=content_type,
                            parent_schema=parent_schema_name,
                            parent_path=parent_path or None,
                            property_name="<additionalProperties>",
                            structural_path=add_path,
                            array_depth=arr_depth,
                            is_additional_properties=True,
                            composition_origin=comp_origin,
                            declared_type=add_type_raw,
                            requiredness=ParameterRequiredness.EXPLICITLY_OPTIONAL,
                            schema_version=schema_version,
                        )
                    )

        _walk(schema_obj, "", None, set(), 0, 0, "direct", tuple())
        return param_records, body_props

    def extract_from_json_payload(
        self,
        raw_json: str,
        *,
        application: str,
        host: str,
        endpoint_path: str,
        http_method: str = "POST",
        content_type: str = "application/json",
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[List[ParameterRecord], List[BodyPropertyRecord]]:
        """Safely inspect an imported JSON request/response payload example preserving structural hierarchy and redacting values."""
        cfg = config or ParameterConfig()
        try:
            obj = json.loads(raw_json)
        except json.JSONDecodeError:
            return [], []

        params: List[ParameterRecord] = []
        props: List[BodyPropertyRecord] = []

        def _walk_json(val: Any, prefix: str, depth: int, arr_depth: int) -> None:
            if depth > cfg.max_structural_path_depth or len(params) >= cfg.max_parameters_per_endpoint:
                return
            if isinstance(val, dict):
                for k, v in val.items():
                    cname, _ = sanitize_param_name(str(k))
                    if not cname:
                        continue
                    spath = f"{prefix}.{cname}" if prefix else cname
                    sens, sens_reasons = classify_sensitivity(cname, structural_path=spath, custom_sensitive_names=cfg.custom_sensitive_names)
                    val_sum, _ = redact_parameter_value(cname, None if isinstance(v, (dict, list)) else str(v), sensitivity=sens)
                    t_str = "array" if isinstance(v, list) else ("object" if isinstance(v, dict) else ("boolean" if isinstance(v, bool) else ("integer" if isinstance(v, int) else ("number" if isinstance(v, float) else "string"))))
                    st = map_structural_type(t_str, None)
                    norm_key = cname.lower() if cfg.case_comparison_policy.value == "case_insensitive_key" else cname
                    sem_cat, _ = classify_semantic_category(norm_key, location="REQUEST_BODY")
                    params.append(
                        ParameterRecord(
                            application=application,
                            host=host,
                            endpoint_path=endpoint_path,
                            http_method=http_method.upper(),
                            original_name=cname,
                            normalized_name=norm_key,
                            structural_path=spath,
                            location=ParameterLocation.REQUEST_BODY,
                            original_location=content_type,
                            structural_type=st,
                            declared_type=t_str,
                            requiredness=ParameterRequiredness.UNKNOWN,
                            evidence_types=[ParameterEvidenceType.IMPORTED_MANUALLY],
                            primary_evidence=ParameterEvidenceType.IMPORTED_MANUALLY,
                            confidence=0.75,
                            sensitivity_label=sens,
                            sensitivity_reasons=sens_reasons,
                            semantic_category=sem_cat,
                            default_value_redacted=val_sum,
                            occurrences=[
                                ParameterOccurrence(
                                    source_stage="manual",
                                    source_type=ParameterEvidenceType.IMPORTED_MANUALLY,
                                    source_location=f"inline:{endpoint_path}",
                                    original_encoded_name=cname,
                                    decoded_name=cname,
                                    value_redacted_summary=val_sum,
                                    confidence=0.75,
                                )
                            ],
                        )
                    )
                    props.append(
                        BodyPropertyRecord(
                            content_type=content_type,
                            parent_path=prefix or None,
                            property_name=cname,
                            structural_path=spath,
                            array_depth=arr_depth,
                            composition_origin="direct",
                            declared_type=t_str,
                            requiredness=ParameterRequiredness.UNKNOWN,
                        )
                    )
                    _walk_json(v, spath, depth + 1, arr_depth)
            elif isinstance(val, list) and val:
                _walk_json(val[0], f"{prefix}[]" if prefix else "[]", depth + 1, arr_depth + 1)

        _walk_json(obj, "", 0, 0)
        return params, props

    def extract_from_safe_xml(
        self,
        raw_xml: str,
        *,
        application: str,
        host: str,
        endpoint_path: str,
        config: Optional[ParameterConfig] = None,
    ) -> List[ParameterRecord]:
        """Extract XML element/attribute parameter candidates using defusedxml (XXE-safe)."""
        cfg = config or ParameterConfig()
        try:
            root = DefusedET.fromstring(raw_xml)
        except Exception:
            return []

        records: List[ParameterRecord] = []

        def _walk_el(el: Any, prefix: str, depth: int) -> None:
            if depth > cfg.max_structural_path_depth or len(records) >= cfg.max_parameters_per_endpoint:
                return
            tag = str(el.tag).split("}")[-1]
            cur_path = f"{prefix}.{tag}" if prefix else tag
            if prefix:
                sens, sens_reasons = classify_sensitivity(tag, structural_path=cur_path, custom_sensitive_names=cfg.custom_sensitive_names)
                val_sum, _ = redact_parameter_value(tag, el.text.strip() if el.text else None, sensitivity=sens)
                records.append(
                    ParameterRecord(
                        application=application,
                        host=host,
                        endpoint_path=endpoint_path,
                        http_method="POST",
                        original_name=tag,
                        normalized_name=tag.lower(),
                        structural_path=cur_path,
                        location=ParameterLocation.REQUEST_BODY,
                        original_location="application/xml",
                        structural_type=ParameterStructuralType.STRING,
                        requiredness=ParameterRequiredness.UNKNOWN,
                        evidence_types=[ParameterEvidenceType.IMPORTED_MANUALLY],
                        primary_evidence=ParameterEvidenceType.IMPORTED_MANUALLY,
                        confidence=0.7,
                        sensitivity_label=sens,
                        sensitivity_reasons=sens_reasons,
                        default_value_redacted=val_sum,
                    )
                )
            for attr_k, attr_v in sorted(el.attrib.items()):
                if len(records) >= cfg.max_parameters_per_endpoint:
                    break
                attr_name = f"@{attr_k}"
                attr_path = f"{cur_path}.{attr_name}"
                sens_a, sr_a = classify_sensitivity(attr_k, structural_path=attr_path, custom_sensitive_names=cfg.custom_sensitive_names)
                val_a, _ = redact_parameter_value(attr_k, str(attr_v), sensitivity=sens_a)
                records.append(
                    ParameterRecord(
                        application=application,
                        host=host,
                        endpoint_path=endpoint_path,
                        http_method="POST",
                        original_name=attr_name,
                        normalized_name=attr_name.lower(),
                        structural_path=attr_path,
                        location=ParameterLocation.REQUEST_BODY,
                        original_location="application/xml",
                        structural_type=ParameterStructuralType.STRING,
                        requiredness=ParameterRequiredness.UNKNOWN,
                        evidence_types=[ParameterEvidenceType.IMPORTED_MANUALLY],
                        primary_evidence=ParameterEvidenceType.IMPORTED_MANUALLY,
                        confidence=0.7,
                        sensitivity_label=sens_a,
                        sensitivity_reasons=sr_a,
                        default_value_redacted=val_a,
                    )
                )
            for child in list(el)[:100]:
                _walk_el(child, cur_path, depth + 1)

        _walk_el(root, "", 0)
        return records
