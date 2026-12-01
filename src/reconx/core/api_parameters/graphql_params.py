"""
ReconX Stage 36 — Static JavaScript & GraphQL Parameter Intelligence Extractor.

Complements Stage 33 by statically extracting URLSearchParams, FormData, Fetch, Axios,
jQuery AJAX, XMLHttpRequest, Angular HTTP client patterns, template literal parameter
placeholders, and GraphQL operation variables/arguments WITHOUT executing JS/GraphQL or
sending introspection requests.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.api_parameters.catalogue import classify_semantic_category
from reconx.core.api_parameters.models import (
    GraphQLParamRecord,
    ParameterConfig,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterOccurrence,
    ParameterRecord,
    ParameterRequiredness,
    ParameterStructuralType,
)
from reconx.core.api_parameters.query_string import QueryStringAnalyzer
from reconx.core.api_parameters.security import (
    classify_sensitivity,
    redact_parameter_value,
    sanitize_param_name,
)


# GraphQL operation header + variable declarations: query GetUsers($id: ID!, $limit: Int = 20)
_GQL_HEADER_VARS_RE = re.compile(
    r"\b(?P<op_type>query|mutation|subscription)\s+(?P<op_name>[A-Za-z_][A-Za-z0-9_]*)\s*\((?P<vars>[^)]+)\)",
    re.IGNORECASE,
)
# Variable item: $limit: Int = 20 or $id: [ID!]!
_GQL_VAR_RE = re.compile(
    r"\$(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?P<dtype>[A-Za-z0-9_\[\]!]+)(?:\s*=\s*(?P<default>[^,)\n]+))?"
)
# Field argument usage inside GraphQL selection: users(limit: 20, role: $role)
_GQL_FIELD_CALL_RE = re.compile(
    r"\b(?P<field>[A-Za-z_][A-Za-z0-9_]*)\s*\((?P<args>[^()]{1,240})\)"
)
_GQL_ARG_RE = re.compile(
    r"\b(?P<arg>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?P<val>[^,)\n]+)"
)

# Static JS patterns complementing Stage 33 AST
_URLSEARCHPARAMS_MUT_RE = re.compile(
    r"\b[A-Za-z_$][A-Za-z0-9_$]*\.(?:append|set|get|has|delete)\(\s*['\"](?P<key>[A-Za-z0-9_.\-\[\]]+)['\"](?:\s*,\s*(?P<val>[^)]+))?\s*\)"
)
_FORMLINE_MUT_RE = re.compile(
    r"(?:formData|fd|bodyForm)\.(?:append|set)\(\s*['\"](?P<key>[A-Za-z0-9_.\-\[\]]+)['\"](?:\s*,\s*(?P<val>[^)]+))?\s*\)",
    re.IGNORECASE,
)
_TEMPLATE_URL_QUERY_RE = re.compile(
    r"`(?P<path>/(?:[^`]*\?[^`]*))`"
)
_CONST_STR_RE = re.compile(
    r"\b(?:const|let|var)\s+(?P<cname>[A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*['\"](?P<cval>[^'\"]{1,200})['\"]"
)
_CLIENT_PARAMS_BLOCK_RE = re.compile(
    r"(?:axios\.\w+|\$\.ajax|http\.(?:get|post|put|delete|patch)|ky\.\w+|fetch)\s*\(\s*['\"`](?P<ep>[^'\"`]{1,200})['\"`][\s\S]{0,240}?\b(?P<sec>params|headers|data)\s*:\s*\{(?P<fields>[^}]{1,400})\}",
    re.IGNORECASE,
)
_OBJ_FIELD_RE = re.compile(r"\b(?P<k>[A-Za-z_][A-Za-z0-9_\-]*)\s*:")


def _map_gql_type(gql_type: Optional[str]) -> ParameterStructuralType:
    if not gql_type:
        return ParameterStructuralType.UNKNOWN
    clean = gql_type.strip("[]! ").lower()
    return {
        "int": ParameterStructuralType.INTEGER,
        "float": ParameterStructuralType.NUMBER,
        "boolean": ParameterStructuralType.BOOLEAN,
        "id": ParameterStructuralType.STRING,
        "string": ParameterStructuralType.STRING,
        "upload": ParameterStructuralType.FILE_BINARY,
    }.get(clean, ParameterStructuralType.OBJECT if gql_type.startswith("[") else ParameterStructuralType.UNKNOWN)


class JsAndGraphQLParamExtractor:
    """Static JS & GraphQL parameter analyzer with strict unknown/dynamic fidelity."""

    def __init__(self) -> None:
        self.qs_analyzer = QueryStringAnalyzer()

    def extract_graphql_from_document(
        self,
        gql_text: str,
        *,
        application: str,
        host: str,
        endpoint_url: Optional[str] = None,
        source_script_url: str = "inline.graphql",
        base_line: int = 1,
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[List[ParameterRecord], List[GraphQLParamRecord]]:
        cfg = config or ParameterConfig()
        if cfg.enable_graphql_extraction is False:
            return [], []

        params: List[ParameterRecord] = []
        gql_records: List[GraphQLParamRecord] = []
        seen: Set[Tuple[str, str, str]] = set()
        ep_path = endpoint_url or "/graphql"

        for m in _GQL_HEADER_VARS_RE.finditer(gql_text):
            op_type = m.group("op_type").lower()
            op_name = m.group("op_name")
            vars_blob = m.group("vars")
            line_no = base_line + gql_text.count("\n", 0, m.start())

            for vm in _GQL_VAR_RE.finditer(vars_blob):
                vname, _ = sanitize_param_name(vm.group("name"))
                dtype = vm.group("dtype")
                raw_def = vm.group("default").strip() if vm.group("default") else None
                is_req = bool(dtype.endswith("!") and raw_def is None)
                sens, sens_reasons = classify_sensitivity(vname, custom_sensitive_names=cfg.custom_sensitive_names)
                def_red, _ = redact_parameter_value(vname, raw_def, sensitivity=sens)
                sem_cat, _ = classify_semantic_category(vname.lower(), location="GRAPHQL_VARIABLE")

                key = (op_name, "variable", vname)
                if key in seen:
                    continue
                seen.add(key)

                occ = ParameterOccurrence(
                    source_stage="stage36_js_gql",
                    source_type=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                    source_location=source_script_url,
                    source_line=line_no,
                    expression_context=f"{op_type} {op_name}(${vname}: {dtype})",
                    original_encoded_name=f"${vname}",
                    decoded_name=vname,
                    value_redacted_summary=def_red,
                    confidence=0.92,
                )
                params.append(
                    ParameterRecord(
                        application=application,
                        host=host,
                        endpoint_path=ep_path,
                        http_method="POST",
                        original_name=vname,
                        normalized_name=vname.lower() if cfg.case_comparison_policy.value == "case_insensitive_key" else vname,
                        structural_path=f"{op_name}.${vname}",
                        location=ParameterLocation.GRAPHQL_VARIABLE,
                        original_location="graphql_variable",
                        structural_type=_map_gql_type(dtype),
                        declared_type=dtype,
                        requiredness=ParameterRequiredness.EXPLICITLY_REQUIRED if is_req else ParameterRequiredness.EXPLICITLY_OPTIONAL,
                        evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
                        primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                        confidence=0.92,
                        sensitivity_label=sens,
                        sensitivity_reasons=sens_reasons,
                        semantic_category=sem_cat,
                        default_value_redacted=def_red,
                        occurrences=[occ],
                    )
                )
                gql_records.append(
                    GraphQLParamRecord(
                        endpoint_url=ep_path,
                        operation_type=op_type,
                        operation_name=op_name,
                        param_kind="variable",
                        param_name=vname,
                        declared_type=dtype,
                        is_required=is_req,
                        has_default=raw_def is not None,
                        default_value_redacted=def_red,
                        source_script_url=source_script_url,
                        source_line=line_no,
                    )
                )

        # Extract static GraphQL field arguments (excluding header var definition match which starts with `$`)
        for fm in _GQL_FIELD_CALL_RE.finditer(gql_text):
            field_name = fm.group("field")
            args_blob = fm.group("args")
            if field_name.lower() in ("query", "mutation", "subscription") or "$" in args_blob.split(":")[0]:
                continue
            line_no = base_line + gql_text.count("\n", 0, fm.start())
            for am in _GQL_ARG_RE.finditer(args_blob):
                aname, _ = sanitize_param_name(am.group("arg"))
                aval = am.group("val").strip()
                key = (field_name, "argument", aname)
                if key in seen:
                    continue
                seen.add(key)
                sens, sens_reasons = classify_sensitivity(aname, custom_sensitive_names=cfg.custom_sensitive_names)
                aval_red, _ = redact_parameter_value(aname, aval, sensitivity=sens)
                sem_cat, _ = classify_semantic_category(aname.lower(), location="GRAPHQL_ARGUMENT")
                params.append(
                    ParameterRecord(
                        application=application,
                        host=host,
                        endpoint_path=ep_path,
                        http_method="POST",
                        original_name=aname,
                        normalized_name=aname.lower() if cfg.case_comparison_policy.value == "case_insensitive_key" else aname,
                        structural_path=f"{field_name}.{aname}",
                        location=ParameterLocation.GRAPHQL_ARGUMENT,
                        original_location="graphql_argument",
                        structural_type=ParameterStructuralType.UNKNOWN,
                        requiredness=ParameterRequiredness.UNKNOWN,
                        evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
                        primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                        confidence=0.82,
                        sensitivity_label=sens,
                        sensitivity_reasons=sens_reasons,
                        semantic_category=sem_cat,
                        default_value_redacted=aval_red,
                    )
                )
                gql_records.append(
                    GraphQLParamRecord(
                        endpoint_url=ep_path,
                        operation_type="field",
                        operation_name=field_name,
                        param_kind="argument",
                        param_name=aname,
                        source_script_url=source_script_url,
                        source_line=line_no,
                    )
                )

        return params, gql_records

    def extract_from_js_source(
        self,
        js_code: str,
        *,
        application: str,
        host: str,
        source_script_url: str = "inline.js",
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[List[ParameterRecord], List[GraphQLParamRecord]]:
        """
        Statically extract parameter clues from JS code using conservative static rules:
        template literals, static constants, URLSearchParams, FormData, client calls & gql``.
        Never executes JS or invents runtime values for dynamic expressions.
        """
        cfg = config or ParameterConfig()
        if cfg.enable_js_parameter_extraction is False:
            return [], []

        params: List[ParameterRecord] = []
        gql_params: List[GraphQLParamRecord] = []

        # Collect static string constants for limited safe constant propagation
        consts: Dict[str, str] = {
            m.group("cname"): m.group("cval")
            for m in _CONST_STR_RE.finditer(js_code)
        }

        # 1. URLSearchParams mutations
        for m in _URLSEARCHPARAMS_MUT_RE.finditer(js_code):
            key, _ = sanitize_param_name(m.group("key"))
            raw_val = (m.group("val") or "").strip()
            line_no = js_code.count("\n", 0, m.start()) + 1
            sens, sens_reasons = classify_sensitivity(key, custom_sensitive_names=cfg.custom_sensitive_names)
            is_dynamic = bool(raw_val and not (raw_val.startswith("'") or raw_val.startswith('"')))
            val_summary = "<dynamic_runtime>" if is_dynamic else redact_parameter_value(key, raw_val.strip("'\""), sensitivity=sens)[0]
            sem_cat, _ = classify_semantic_category(key.lower(), location="QUERY")
            occ = ParameterOccurrence(
                source_stage="stage36_js",
                source_type=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                source_location=source_script_url,
                source_line=line_no,
                expression_context=f"URLSearchParams({key})",
                original_encoded_name=key,
                decoded_name=key,
                value_redacted_summary=val_summary,
                confidence=0.88,
            )
            params.append(
                ParameterRecord(
                    application=application,
                    host=host,
                    endpoint_path="/",
                    http_method="ANY",
                    original_name=key,
                    normalized_name=key.lower(),
                    structural_path=key,
                    location=ParameterLocation.QUERY,
                    original_location="js_urlsearchparams",
                    structural_type=ParameterStructuralType.UNKNOWN,
                    requiredness=ParameterRequiredness.UNKNOWN,
                    evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
                    primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                    confidence=0.88,
                    sensitivity_label=sens,
                    sensitivity_reasons=sens_reasons,
                    semantic_category=sem_cat,
                    default_value_redacted=val_summary,
                    occurrences=[occ],
                )
            )

        # 2. FormData append/set -> FORM_FIELD
        for m in _FORMLINE_MUT_RE.finditer(js_code):
            key, _ = sanitize_param_name(m.group("key"))
            line_no = js_code.count("\n", 0, m.start()) + 1
            sens, sens_reasons = classify_sensitivity(key, custom_sensitive_names=cfg.custom_sensitive_names)
            sem_cat, _ = classify_semantic_category(key.lower(), location="FORM_FIELD")
            params.append(
                ParameterRecord(
                    application=application,
                    host=host,
                    endpoint_path="/",
                    http_method="POST",
                    original_name=key,
                    normalized_name=key.lower(),
                    structural_path=key,
                    location=ParameterLocation.FORM_FIELD,
                    original_location="js_formdata",
                    structural_type=ParameterStructuralType.UNKNOWN,
                    requiredness=ParameterRequiredness.UNKNOWN,
                    evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
                    primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                    confidence=0.86,
                    sensitivity_label=sens,
                    sensitivity_reasons=sens_reasons,
                    semantic_category=sem_cat,
                    occurrences=[
                        ParameterOccurrence(
                            source_stage="stage36_js",
                            source_type=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                            source_location=source_script_url,
                            source_line=line_no,
                            expression_context=f"FormData({key})",
                            original_encoded_name=key,
                            decoded_name=key,
                            confidence=0.86,
                        )
                    ],
                )
            )

        # 3. Template literals with safe static constant substitution (leaving unknown vars as {var})
        for tm in _TEMPLATE_URL_QUERY_RE.finditer(js_code):
            raw_tpl = tm.group("path")
            resolved_tpl = re.sub(
                r"\$\{([A-Za-z_$][A-Za-z0-9_$]*)\}",
                lambda x: consts[x.group(1)] if x.group(1) in consts else f"{{{x.group(1)}}}",
                raw_tpl,
            )
            q_recs, _ = self.qs_analyzer.analyze_url(
                f"https://{host}{resolved_tpl}",
                application=application,
                host=host,
                http_method="GET",
                source_stage="stage36_js",
                evidence_type=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                config=cfg,
            )
            line_no = js_code.count("\n", 0, tm.start()) + 1
            for qr in q_recs:
                for occ in qr.occurrences:
                    occ.source_location = source_script_url
                    occ.source_line = line_no
                params.append(qr)

        # 4. Fetch / Axios / jQuery / Angular / Ky parameter object blocks
        for cm in _CLIENT_PARAMS_BLOCK_RE.finditer(js_code):
            ep_str = cm.group("ep")
            sec = cm.group("sec").lower()
            fields_blob = cm.group("fields")
            line_no = js_code.count("\n", 0, cm.start()) + 1
            loc = (
                ParameterLocation.HEADER
                if sec == "headers"
                else (ParameterLocation.REQUEST_BODY if sec == "data" else ParameterLocation.QUERY)
            )
            ep_path = ep_str.split("?")[0] if ep_str.startswith("/") else "/"
            for fm in _OBJ_FIELD_RE.finditer(fields_blob):
                fname, _ = sanitize_param_name(fm.group("k"))
                sens, sens_reasons = classify_sensitivity(fname, custom_sensitive_names=cfg.custom_sensitive_names)
                sem_cat, _ = classify_semantic_category(fname.lower(), location=loc.value)
                params.append(
                    ParameterRecord(
                        application=application,
                        host=host,
                        endpoint_path=ep_path,
                        http_method="ANY",
                        original_name=fname,
                        normalized_name=fname.lower(),
                        structural_path=fname,
                        location=loc,
                        original_location=f"js_client_{sec}",
                        structural_type=ParameterStructuralType.UNKNOWN,
                        requiredness=ParameterRequiredness.UNKNOWN,
                        evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
                        primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                        confidence=0.85,
                        sensitivity_label=sens,
                        sensitivity_reasons=sens_reasons,
                        semantic_category=sem_cat,
                        occurrences=[
                            ParameterOccurrence(
                                source_stage="stage36_js",
                                source_type=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                                source_location=source_script_url,
                                source_line=line_no,
                                expression_context=f"{sec} object on {ep_path}",
                                original_encoded_name=fname,
                                decoded_name=fname,
                                confidence=0.85,
                            )
                        ],
                    )
                )

        # 5. Embedded GraphQL blocks (gql`...` or explicit query/mutation blocks)
        gp, grecs = self.extract_graphql_from_document(
            js_code,
            application=application,
            host=host,
            source_script_url=source_script_url,
            config=cfg,
        )
        params.extend(gp)
        gql_params.extend(grecs)

        return params, gql_params
