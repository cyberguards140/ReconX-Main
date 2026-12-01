"""
ReconX Stage 36 — Multi-Stage Cross-Source Parameter Ingestion Engine.

Passively harvests parameter evidence across Stages 34, 35, 33, 25, 27, 30, and 24
without re-executing requests, submitting forms, or invoking JS/GraphQL operations.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_parameters.body_extractor import BodyPropertyExtractor, map_structural_type
from reconx.core.api_parameters.catalogue import classify_semantic_category
from reconx.core.api_parameters.graphql_params import JsAndGraphQLParamExtractor
from reconx.core.api_parameters.headers_cookies import HeaderCookieAnalyzer
from reconx.core.api_parameters.models import (
    BodyPropertyRecord,
    GraphQLParamRecord,
    HeaderCookieRecord,
    ParameterConfig,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterOccurrence,
    ParameterRecord,
    ParameterRequiredness,
    ParameterSourceRecord,
    ParameterStructuralType,
    QueryStringStructure,
)
from reconx.core.api_parameters.query_string import (
    QueryStringAnalyzer,
    extract_path_parameters_from_url,
    normalize_key_for_comparison,
)
from reconx.core.api_parameters.security import (
    classify_sensitivity,
    redact_parameter_value,
    redact_url_query_values,
    sanitize_param_name,
)
from reconx.core.api_schema.service import api_schema_service
from reconx.core.app_structure.service import application_structure_service
from reconx.core.archive.service import archive_service
from reconx.core.crawler.service import crawl_service
from reconx.core.http.models import HttpResponseObservation
from reconx.core.js_endpoints.models import ParameterType as JsParamType
from reconx.core.js_endpoints.service import js_endpoint_service


def _host_of(url_or_host: Optional[str], default_host: str) -> str:
    if not url_or_host:
        return default_host.lower()
    s = str(url_or_host).strip().lower()
    if "://" in s:
        return (urlsplit(s).hostname or default_host).lower()
    return s.split(":")[0].split("/")[0].lower() or default_host.lower()


def _path_of(url_or_path: Optional[str]) -> str:
    if not url_or_path:
        return "/"
    s = str(url_or_path).strip()
    if "://" in s:
        return urlsplit(s).path or "/"
    return s.split("?")[0] or "/"


def _matches_target(candidate: str, target_host: str) -> bool:
    if not target_host or target_host in ("local", "inline", "default", "all", "*"):
        return True
    ch = _host_of(candidate, "")
    if not ch:
        return candidate.startswith("/")
    return ch == target_host or ch.endswith(f".{target_host}")


class StageParameterIngestor:
    """Ingests parameter intelligence from Stages 24–35 plus optional manual URLs/JS/JSON payloads."""

    def __init__(self) -> None:
        self.qs_analyzer = QueryStringAnalyzer()
        self.body_extractor = BodyPropertyExtractor()
        self.hc_analyzer = HeaderCookieAnalyzer()
        self.js_gql_extractor = JsAndGraphQLParamExtractor()

    def collect_all(
        self,
        *,
        target: str,
        config: ParameterConfig,
        stage34_session_id: Optional[str] = None,
        stage35_session_id: Optional[str] = None,
        stage33_session_id: Optional[str] = None,
        raw_urls: Optional[List[str]] = None,
        raw_js_sources: Optional[List[Tuple[str, str]]] = None,
        raw_json_bodies: Optional[List[Tuple[str, str, str]]] = None,
        http_observations: Optional[List[HttpResponseObservation]] = None,
        is_cancelled: Optional[Any] = None,
    ) -> Tuple[
        List[ParameterRecord],
        List[QueryStringStructure],
        List[BodyPropertyRecord],
        List[HeaderCookieRecord],
        List[GraphQLParamRecord],
        List[ParameterSourceRecord],
    ]:
        target_host = _host_of(target, "local")
        params: List[ParameterRecord] = []
        qs_structs: List[QueryStringStructure] = []
        body_props: List[BodyPropertyRecord] = []
        hc_records: List[HeaderCookieRecord] = []
        gql_params: List[GraphQLParamRecord] = []
        sources: List[ParameterSourceRecord] = []

        def _cancelled() -> bool:
            return bool(is_cancelled and is_cancelled())

        # 1. Stage 34 — API Endpoint Intelligence
        s34_count = 0
        s34_sessions = []
        if stage34_session_id:
            s = api_intel_service.get_session(stage34_session_id)
            if s:
                s34_sessions = [s]
        else:
            for meta in api_intel_service.list_sessions():
                s = api_intel_service.get_session(meta["session_id"])
                if s and _matches_target(s.target, target_host):
                    s34_sessions.append(s)

        for s34 in s34_sessions:
            if _cancelled():
                break
            app_name = _host_of(s34.target, target_host)
            for ep in s34.endpoints:
                ep_host = _host_of(ep.host or ep.base_url or ep.canonical_url, app_name)
                if "?" in (ep.raw_reference or "") and config.enable_query_string_extraction is not False:
                    q_recs, q_st = self.qs_analyzer.analyze_url(
                        ep.raw_reference if "://" in ep.raw_reference else f"https://{ep_host}{ep.raw_reference}",
                        application=app_name,
                        host=ep_host,
                        http_method=ep.http_method or "GET",
                        source_stage="stage34",
                        evidence_type=ParameterEvidenceType.EXPLICITLY_PRESENT_IN_URL,
                        endpoint_id=ep.endpoint_id,
                        config=config,
                    )
                    params.extend(q_recs)
                    qs_structs.extend(q_st)
                    s34_count += len(q_recs)

                for ap in ep.parameters or []:
                    clean_n, _ = sanitize_param_name(ap.name)
                    if not clean_n:
                        continue
                    loc_map = {
                        "path": ParameterLocation.PATH,
                        "query": ParameterLocation.QUERY,
                        "header": ParameterLocation.HEADER,
                        "cookie": ParameterLocation.COOKIE,
                        "body": ParameterLocation.REQUEST_BODY,
                        "form": ParameterLocation.FORM_FIELD,
                    }
                    raw_loc = ap.location.value if hasattr(ap.location, "value") else str(ap.location)
                    ploc = loc_map.get(raw_loc.lower(), ParameterLocation.UNKNOWN)
                    norm_n = normalize_key_for_comparison(clean_n, config.case_comparison_policy)
                    sens, s_reasons = classify_sensitivity(clean_n, custom_sensitive_names=config.custom_sensitive_names)
                    red_ex, _ = redact_parameter_value(clean_n, ap.example_value, sensitivity=sens)
                    sem_cat, _ = classify_semantic_category(norm_n, location=ploc.value)
                    req_enum = (
                        ParameterRequiredness.INFERRED_REQUIRED
                        if ploc == ParameterLocation.PATH
                        else (ParameterRequiredness.EXPLICITLY_REQUIRED if ap.required else ParameterRequiredness.UNKNOWN)
                    )
                    st = map_structural_type(ap.data_type, None) if config.enable_type_normalization is not False else ParameterStructuralType.UNKNOWN
                    occ = ParameterOccurrence(
                        source_stage="stage34",
                        source_type=ParameterEvidenceType.EXPLICITLY_PRESENT_IN_URL if ploc in (ParameterLocation.QUERY, ParameterLocation.PATH) else ParameterEvidenceType.INFERRED_FROM_PATTERN,
                        source_location=redact_url_query_values(ep.canonical_url),
                        original_encoded_name=clean_n,
                        decoded_name=clean_n,
                        value_redacted_summary=red_ex,
                        confidence=float(getattr(ep, "confidence", 0.85)),
                    )
                    params.append(
                        ParameterRecord(
                            application=app_name,
                            host=ep_host,
                            endpoint_id=ep.endpoint_id,
                            endpoint_path=ep.canonical_path,
                            http_method=(ep.http_method or "ANY").upper(),
                            original_name=clean_n,
                            normalized_name=norm_n,
                            structural_path=clean_n,
                            location=ploc,
                            original_location=raw_loc,
                            structural_type=st,
                            declared_type=ap.data_type,
                            requiredness=req_enum,
                            evidence_types=[occ.source_type],
                            primary_evidence=occ.source_type,
                            confidence=occ.confidence,
                            sensitivity_label=sens,
                            sensitivity_reasons=s_reasons,
                            semantic_category=sem_cat,
                            default_value_redacted=red_ex,
                            occurrences=[occ],
                        )
                    )
                    s34_count += 1
            if s34_count:
                sources.append(ParameterSourceRecord(source_stage="stage34", source_ref=s34.session_id, records_extracted=s34_count))

        # 2. Stage 35 — OpenAPI / Swagger / JSON Schema Intelligence
        if config.enable_spec_parameter_extraction is not False and not _cancelled():
            s35_sessions = []
            if stage35_session_id:
                s = api_schema_service.get_session(stage35_session_id)
                if s:
                    s35_sessions = [s]
            else:
                for smeta in api_schema_service.list_sessions(limit=50):
                    s = api_schema_service.get_session(smeta["session_id"])
                    if s and _matches_target(s.target, target_host):
                        s35_sessions.append(s)

            loc_map_s35 = {
                "path": ParameterLocation.PATH,
                "query": ParameterLocation.QUERY,
                "header": ParameterLocation.HEADER,
                "cookie": ParameterLocation.COOKIE,
                "formData": ParameterLocation.FORM_FIELD,
                "body": ParameterLocation.REQUEST_BODY,
            }
            for s35 in s35_sessions:
                app_name = _host_of(s35.target, target_host)
                s35_cnt = 0
                for spec in s35.specs:
                    spec_host = _host_of(spec.servers[0].resolved_base_url if spec.servers else s35.target, app_name)
                    raw_doc: Dict[str, Any] = {}
                    if spec.raw_redacted_text:
                        try:
                            raw_doc = json.loads(spec.raw_redacted_text)
                        except Exception:
                            raw_doc = {}

                    for op in spec.operations:
                        if _cancelled():
                            break
                        ep_path = op.normalized_path
                        m_upper = op.http_method.upper()

                        # A) Direct OpenAPI/Swagger parameters
                        for sp in op.parameters:
                            clean_n, _ = sanitize_param_name(sp.name)
                            if not clean_n:
                                continue
                            ploc = loc_map_s35.get(sp.location, ParameterLocation.UNKNOWN)
                            norm_n = normalize_key_for_comparison(clean_n, config.case_comparison_policy)
                            sens, s_reasons = classify_sensitivity(clean_n, custom_sensitive_names=config.custom_sensitive_names)
                            red_ex, _ = redact_parameter_value(clean_n, sp.default_value_redacted, sensitivity=sens)
                            sem_cat, _ = classify_semantic_category(norm_n, location=ploc.value)
                            st = map_structural_type(sp.schema_type, sp.schema_format, sp.enum_values) if config.enable_type_normalization is not False else ParameterStructuralType.UNKNOWN
                            req_enum = ParameterRequiredness.EXPLICITLY_REQUIRED if sp.required else ParameterRequiredness.EXPLICITLY_OPTIONAL
                            occ = ParameterOccurrence(
                                source_stage="stage35",
                                source_type=ParameterEvidenceType.EXPLICITLY_DOCUMENTED,
                                source_location=f"{spec.source_location}#paths/{ep_path}/{m_upper}",
                                original_encoded_name=clean_n,
                                decoded_name=clean_n,
                                value_redacted_summary=red_ex,
                                confidence=0.98,
                            )
                            rec = ParameterRecord(
                                application=app_name,
                                host=spec_host,
                                endpoint_path=ep_path,
                                http_method=m_upper,
                                original_name=clean_n,
                                normalized_name=norm_n,
                                structural_path=clean_n,
                                location=ploc,
                                original_location=sp.location,
                                structural_type=st,
                                declared_type=sp.schema_type,
                                declared_format=sp.schema_format,
                                requiredness=req_enum,
                                evidence_types=[ParameterEvidenceType.EXPLICITLY_DOCUMENTED],
                                primary_evidence=ParameterEvidenceType.EXPLICITLY_DOCUMENTED,
                                confidence=0.98,
                                sensitivity_label=sens,
                                sensitivity_reasons=s_reasons,
                                semantic_category=sem_cat,
                                enum_values=sp.enum_values,
                                constraints={"pattern": sp.pattern} if sp.pattern else {},
                                default_value_redacted=red_ex,
                                is_deprecated=op.deprecated or sp.deprecated,
                                occurrences=[occ],
                            )
                            params.append(rec)
                            s35_cnt += 1
                            if ploc in (ParameterLocation.HEADER, ParameterLocation.COOKIE):
                                _, hc_obj = (
                                    self.hc_analyzer.analyze_header(clean_n, sp.default_value_redacted, application=app_name, host=spec_host, endpoint_path=ep_path, http_method=m_upper, source_stage="stage35", evidence_type=ParameterEvidenceType.EXPLICITLY_DOCUMENTED, config=config)
                                    if ploc == ParameterLocation.HEADER
                                    else self.hc_analyzer.analyze_cookie(clean_n, application=app_name, host=spec_host, endpoint_path=ep_path, http_method=m_upper, source_stage="stage35", evidence_type=ParameterEvidenceType.EXPLICITLY_DOCUMENTED, config=config)
                                )
                                hc_records.append(hc_obj)

                        # B) Request-Body nested schema properties
                        raw_paths = raw_doc.get("paths") if isinstance(raw_doc.get("paths"), dict) else {}
                        raw_item = raw_paths.get(op.path) if isinstance(raw_paths.get(op.path), dict) else {}
                        raw_op = raw_item.get(op.http_method.lower()) if isinstance(raw_item.get(op.http_method.lower()), dict) else {}
                        raw_rb = raw_op.get("requestBody") if isinstance(raw_op.get("requestBody"), dict) else {}
                        raw_content = raw_rb.get("content") if isinstance(raw_rb.get("content"), dict) else {}

                        if raw_content:
                            for ct, media_obj in raw_content.items():
                                s_obj = media_obj.get("schema") if isinstance(media_obj, dict) else None
                                if s_obj is not None:
                                    b_recs, b_props = self.body_extractor.extract_from_schema_node(
                                        schema_obj=s_obj,
                                        root_doc=raw_doc,
                                        application=app_name,
                                        host=spec_host,
                                        endpoint_path=ep_path,
                                        http_method=m_upper,
                                        content_type=str(ct),
                                        spec_id=spec.spec_id,
                                        operation_id=op.operation_id,
                                        schema_version=spec.declared_version,
                                        location=ParameterLocation.REQUEST_BODY,
                                        config=config,
                                    )
                                    params.extend(b_recs)
                                    body_props.extend(b_props)
                                    s35_cnt += len(b_recs)
                        else:
                            # Fallback to NormalizedRequestBody summary (e.g. Swagger 2.0 body or thin spec)
                            for rb in op.request_bodies:
                                synth_schema: Dict[str, Any] = {"$ref": rb.schema_ref} if (rb.schema_ref and raw_doc) else {
                                    "type": rb.schema_type or "object",
                                    "required": rb.required_fields,
                                    "properties": rb.schema_summary.get("properties") or {p: {"type": "string"} for p in rb.property_names},
                                }
                                b_recs, b_props = self.body_extractor.extract_from_schema_node(
                                    schema_obj=synth_schema,
                                    root_doc=raw_doc,
                                    application=app_name,
                                    host=spec_host,
                                    endpoint_path=ep_path,
                                    http_method=m_upper,
                                    content_type=rb.content_type,
                                    spec_id=spec.spec_id,
                                    operation_id=op.operation_id,
                                    schema_version=spec.declared_version,
                                    location=ParameterLocation.REQUEST_BODY,
                                    config=config,
                                )
                                params.extend(b_recs)
                                body_props.extend(b_props)
                                s35_cnt += len(b_recs)

                if s35_cnt:
                    sources.append(ParameterSourceRecord(source_stage="stage35", source_ref=s35.session_id, records_extracted=s35_cnt))

        # 3. Stage 33 — JavaScript Endpoint & Reference Intelligence + Optional Raw JS Snippets
        if config.enable_js_parameter_extraction is not False and not _cancelled():
            s33_sessions = []
            if stage33_session_id:
                s = js_endpoint_service.get_session(stage33_session_id)
                if s:
                    s33_sessions = [s]
            else:
                for js_sess in list(js_endpoint_service._sessions.values()):
                    if _matches_target(js_sess.target, target_host):
                        s33_sessions.append(js_sess)

            for js_sess in s33_sessions:
                app_name = _host_of(js_sess.target, target_host)
                ep_lookup = {e.endpoint_id: e for e in js_sess.endpoints}
                js_cnt = 0

                for jp in js_sess.parameters:
                    parent_ep = ep_lookup.get(jp.endpoint_id)
                    ep_path = parent_ep.base_path or _path_of(parent_ep.normalized_endpoint) if parent_ep else "/"
                    ep_host = _host_of(parent_ep.host if parent_ep else js_sess.target, app_name)
                    ep_method = (parent_ep.http_method or "ANY").upper() if parent_ep else "ANY"
                    ploc = (
                        ParameterLocation.PATH
                        if jp.param_type == JsParamType.PATH_PLACEHOLDER
                        else (
                            ParameterLocation.REQUEST_BODY
                            if jp.param_type == JsParamType.BODY_FIELD
                            else (ParameterLocation.HEADER if jp.param_type == JsParamType.HEADER else ParameterLocation.QUERY)
                        )
                    )
                    clean_n, _ = sanitize_param_name(jp.param_name)
                    norm_n = normalize_key_for_comparison(clean_n, config.case_comparison_policy)
                    sens, s_reasons = classify_sensitivity(clean_n, custom_sensitive_names=config.custom_sensitive_names)
                    red_ex, _ = redact_parameter_value(clean_n, jp.example_literal, sensitivity=sens)
                    sem_cat, _ = classify_semantic_category(norm_n, location=ploc.value)
                    occ = ParameterOccurrence(
                        source_stage="stage33",
                        source_type=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                        source_location=jp.source_script_url,
                        source_line=jp.source_line,
                        expression_context=parent_ep.raw_reference if parent_ep else None,
                        original_encoded_name=clean_n,
                        decoded_name=clean_n,
                        value_redacted_summary=red_ex,
                        confidence=float(parent_ep.confidence if parent_ep else 0.85),
                    )
                    params.append(
                        ParameterRecord(
                            application=app_name,
                            host=ep_host,
                            endpoint_id=jp.endpoint_id,
                            endpoint_path=ep_path,
                            http_method=ep_method,
                            original_name=clean_n,
                            normalized_name=norm_n,
                            structural_path=clean_n,
                            location=ploc,
                            original_location=jp.param_type.value,
                            structural_type=ParameterStructuralType.UNKNOWN,
                            requiredness=ParameterRequiredness.INFERRED_REQUIRED if ploc == ParameterLocation.PATH else ParameterRequiredness.UNKNOWN,
                            evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
                            primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
                            confidence=occ.confidence,
                            sensitivity_label=sens,
                            sensitivity_reasons=s_reasons,
                            semantic_category=sem_cat,
                            default_value_redacted=red_ex,
                            occurrences=[occ],
                        )
                    )
                    js_cnt += 1

                if config.enable_graphql_extraction is not False:
                    for gref in js_sess.graphql_refs:
                        if gref.raw_document_snippet:
                            gp, grecs = self.js_gql_extractor.extract_graphql_from_document(
                                gref.raw_document_snippet,
                                application=app_name,
                                host=app_name,
                                endpoint_url=gref.endpoint_url or "/graphql",
                                source_script_url=gref.source_script_url,
                                base_line=gref.source_line or 1,
                                config=config,
                            )
                            params.extend(gp)
                            gql_params.extend(grecs)
                            js_cnt += len(gp)

                if js_cnt:
                    sources.append(ParameterSourceRecord(source_stage="stage33", source_ref=js_sess.session_id, records_extracted=js_cnt))

            for script_url, js_code in (raw_js_sources or []):
                if _cancelled():
                    break
                jp_recs, gql_recs = self.js_gql_extractor.extract_from_js_source(
                    js_code,
                    application=target_host,
                    host=target_host,
                    source_script_url=script_url,
                    config=config,
                )
                params.extend(jp_recs)
                gql_params.extend(gql_recs)
                if jp_recs:
                    sources.append(ParameterSourceRecord(source_stage="stage36_js", source_ref=script_url, records_extracted=len(jp_recs)))

        # 4. Stages 25 & 30 — Crawler Resources & HTML Forms
        if not _cancelled():
            for cid, csess in list(crawl_service._sessions.items()):
                if not _matches_target(csess.target, target_host):
                    continue
                app_name = _host_of(csess.target, target_host)
                c_cnt = 0
                if config.enable_query_string_extraction is not False:
                    for res in crawl_service._resources.get(cid, []):
                        u = str(res.url or res.normalized_url or "")
                        if "?" in u:
                            qr, qs = self.qs_analyzer.analyze_url(
                                u,
                                application=app_name,
                                host=_host_of(u, app_name),
                                http_method="GET",
                                source_stage="stage25",
                                evidence_type=ParameterEvidenceType.EXPLICITLY_PRESENT_IN_URL,
                                associated_page=res.parent_url,
                                config=config,
                            )
                            params.extend(qr)
                            qs_structs.extend(qs)
                            c_cnt += len(qr)
                if config.enable_html_form_extraction is not False:
                    for form in crawl_service._forms.get(cid, []):
                        act_path = _path_of(form.normalized_action or form.action)
                        act_host = _host_of(form.normalized_action or form.action, app_name)
                        m_up = (form.method or "GET").upper()
                        for fld in form.inputs:
                            cname, _ = sanitize_param_name(fld.name)
                            if not cname:
                                continue
                            norm_n = normalize_key_for_comparison(cname, config.case_comparison_policy)
                            sens, s_reasons = classify_sensitivity(cname, custom_sensitive_names=config.custom_sensitive_names)
                            sem_cat, _ = classify_semantic_category(norm_n, location="FORM_FIELD")
                            ftype = ParameterStructuralType.FILE_BINARY if fld.field_type == "file" else (
                                ParameterStructuralType.EMAIL if fld.field_type == "email" else ParameterStructuralType.STRING
                            )
                            occ = ParameterOccurrence(
                                source_stage="stage25",
                                source_type=ParameterEvidenceType.EXTRACTED_FROM_HTML_FORM,
                                source_location=redact_url_query_values(form.associated_page_url),
                                expression_context=f"form[{m_up}]:{act_path}",
                                original_encoded_name=cname,
                                decoded_name=cname,
                                confidence=0.90,
                            )
                            params.append(
                                ParameterRecord(
                                    application=app_name,
                                    host=act_host,
                                    endpoint_path=act_path,
                                    http_method=m_up,
                                    original_name=cname,
                                    normalized_name=norm_n,
                                    structural_path=cname,
                                    location=ParameterLocation.FORM_FIELD,
                                    original_location="html_form",
                                    structural_type=ftype,
                                    declared_type=fld.field_type,
                                    requiredness=ParameterRequiredness.EXPLICITLY_REQUIRED if fld.required else ParameterRequiredness.EXPLICITLY_OPTIONAL,
                                    evidence_types=[ParameterEvidenceType.EXTRACTED_FROM_HTML_FORM],
                                    primary_evidence=ParameterEvidenceType.EXTRACTED_FROM_HTML_FORM,
                                    confidence=0.90,
                                    sensitivity_label=sens,
                                    sensitivity_reasons=s_reasons,
                                    semantic_category=sem_cat,
                                    occurrences=[occ],
                                )
                            )
                            c_cnt += 1
                if c_cnt:
                    sources.append(ParameterSourceRecord(source_stage="stage25", source_ref=cid, records_extracted=c_cnt))

            if config.enable_html_form_extraction is not False:
                for snap_id, snap in list(application_structure_service._snapshots.items()):
                    if not _matches_target(snap.target, target_host):
                        continue
                    app_name = _host_of(snap.target, target_host)
                    st30_cnt = 0
                    for form in application_structure_service._forms_by_snapshot.get(snap_id, []):
                        act_path = _path_of(form.action_url)
                        m_up = (form.method or "GET").upper()
                        for fld in form.fields or []:
                            fname = fld.get("name") if isinstance(fld, dict) else str(fld)
                            cname, _ = sanitize_param_name(str(fname or ""))
                            if not cname:
                                continue
                            norm_n = normalize_key_for_comparison(cname, config.case_comparison_policy)
                            sens, s_reasons = classify_sensitivity(cname, custom_sensitive_names=config.custom_sensitive_names)
                            sem_cat, _ = classify_semantic_category(norm_n, location="FORM_FIELD")
                            params.append(
                                ParameterRecord(
                                    application=app_name,
                                    host=_host_of(form.action_url, app_name),
                                    endpoint_path=act_path,
                                    http_method=m_up,
                                    original_name=cname,
                                    normalized_name=norm_n,
                                    structural_path=cname,
                                    location=ParameterLocation.FORM_FIELD,
                                    original_location="app_structure_form",
                                    structural_type=ParameterStructuralType.UNKNOWN,
                                    requiredness=ParameterRequiredness.UNKNOWN,
                                    evidence_types=[ParameterEvidenceType.EXTRACTED_FROM_HTML_FORM],
                                    primary_evidence=ParameterEvidenceType.EXTRACTED_FROM_HTML_FORM,
                                    confidence=0.85,
                                    sensitivity_label=sens,
                                    sensitivity_reasons=s_reasons,
                                    semantic_category=sem_cat,
                                )
                            )
                            st30_cnt += 1
                    if st30_cnt:
                        sources.append(ParameterSourceRecord(source_stage="stage30", source_ref=snap_id, records_extracted=st30_cnt))

        # 5. Stage 27 — Historical URL & Parameter Summaries
        if config.enable_historical_ingestion is not False and not _cancelled():
            for aid, asess in list(archive_service._sessions.items()):
                if not _matches_target(asess.target, target_host):
                    continue
                app_name = _host_of(asess.target, target_host)
                h_cnt = 0
                for raw_rec in archive_service._raw_records.get(aid, []):
                    if raw_rec.query_string and config.enable_query_string_extraction is not False:
                        qr, qs = self.qs_analyzer.analyze_url(
                            raw_rec.raw_url,
                            application=app_name,
                            host=_host_of(raw_rec.hostname, app_name),
                            http_method="GET",
                            source_stage="stage27",
                            evidence_type=ParameterEvidenceType.HISTORICAL_ONLY,
                            config=config,
                        )
                        params.extend(qr)
                        qs_structs.extend(qs)
                        h_cnt += len(qr)
                for hsum in archive_service._summaries.get(aid, []):
                    for hqp in hsum.query_parameters or []:
                        cname, _ = sanitize_param_name(hqp.param_name)
                        if not cname:
                            continue
                        norm_n = normalize_key_for_comparison(cname, config.case_comparison_policy)
                        sens, s_reasons = classify_sensitivity(cname, custom_sensitive_names=config.custom_sensitive_names)
                        red_ex, _ = redact_parameter_value(cname, hqp.example_value, sensitivity=sens)
                        sem_cat, _ = classify_semantic_category(norm_n, location="QUERY")
                        params.append(
                            ParameterRecord(
                                application=app_name,
                                host=_host_of(hsum.hostname, app_name),
                                endpoint_path=hsum.path or "/",
                                http_method="GET",
                                original_name=cname,
                                normalized_name=norm_n,
                                structural_path=cname,
                                location=ParameterLocation.QUERY,
                                original_location="historical_url",
                                structural_type=ParameterStructuralType.UNKNOWN,
                                requiredness=ParameterRequiredness.UNKNOWN,
                                evidence_types=[ParameterEvidenceType.HISTORICAL_ONLY],
                                primary_evidence=ParameterEvidenceType.HISTORICAL_ONLY,
                                confidence=0.72,
                                sensitivity_label=sens,
                                sensitivity_reasons=s_reasons,
                                semantic_category=sem_cat,
                                default_value_redacted=red_ex,
                                occurrence_count=max(1, hqp.occurrence_count),
                            )
                        )
                        h_cnt += 1
                if h_cnt:
                    sources.append(ParameterSourceRecord(source_stage="stage27", source_ref=aid, records_extracted=h_cnt))

        # 6. Stage 24 — HTTP Observations (headers, cookies, URLs)
        if config.enable_http_metadata_correlation is not False and not _cancelled():
            for obs in (http_observations or []):
                obs_host = _host_of(obs.target or obs.final_url, target_host)
                obs_path = _path_of(obs.final_url or obs.requested_url)
                obs_method = obs.method.value if hasattr(obs.method, "value") else str(obs.method)
                h_cnt = 0

                for url_cand in (obs.requested_url, obs.final_url):
                    if url_cand and "?" in url_cand and config.enable_query_string_extraction is not False:
                        qr, qs = self.qs_analyzer.analyze_url(
                            url_cand,
                            application=obs_host,
                            host=obs_host,
                            http_method=obs_method,
                            source_stage="stage24",
                            evidence_type=ParameterEvidenceType.EXPLICITLY_OBSERVED_IN_HTTP,
                            config=config,
                        )
                        params.extend(qr)
                        qs_structs.extend(qs)
                        h_cnt += len(qr)

                for hdr_name, hdr_val in (obs.headers or {}).items():
                    rec, hc = self.hc_analyzer.analyze_header(
                        hdr_name,
                        hdr_val,
                        application=obs_host,
                        host=obs_host,
                        endpoint_path=obs_path,
                        http_method=obs_method,
                        source_stage="stage24",
                        evidence_type=ParameterEvidenceType.EXPLICITLY_OBSERVED_IN_HTTP,
                        config=config,
                    )
                    params.append(rec)
                    hc_records.append(hc)
                    h_cnt += 1

                for cookie in (obs.cookies or []):
                    rec, hc = self.hc_analyzer.analyze_cookie(
                        cookie,
                        application=obs_host,
                        host=obs_host,
                        endpoint_path=obs_path,
                        http_method=obs_method,
                        source_stage="stage24",
                        evidence_type=ParameterEvidenceType.EXPLICITLY_OBSERVED_IN_HTTP,
                        config=config,
                    )
                    params.append(rec)
                    hc_records.append(hc)
                    h_cnt += 1

                if h_cnt:
                    sources.append(ParameterSourceRecord(source_stage="stage24", source_ref=obs.observation_id, records_extracted=h_cnt))

        # 7. Manual raw URLs & JSON body snippets
        for raw_u in (raw_urls or []):
            if _cancelled():
                break
            u_host = _host_of(raw_u, target_host)
            p_recs, _ = extract_path_parameters_from_url(
                raw_u,
                application=u_host,
                host=u_host,
                http_method="GET",
                source_stage="manual",
                evidence_type=ParameterEvidenceType.IMPORTED_MANUALLY,
                config=config,
            )
            params.extend(p_recs)
            if "?" in raw_u and config.enable_query_string_extraction is not False:
                qr, qs = self.qs_analyzer.analyze_url(
                    raw_u,
                    application=u_host,
                    host=u_host,
                    http_method="GET",
                    source_stage="manual",
                    evidence_type=ParameterEvidenceType.EXPLICITLY_PRESENT_IN_URL,
                    config=config,
                )
                params.extend(qr)
                qs_structs.extend(qs)
            sources.append(ParameterSourceRecord(source_stage="manual", source_ref=redact_url_query_values(raw_u), records_extracted=len(p_recs) + len(qs if "?" in raw_u else [])))

        for ep_path, ct, raw_body in (raw_json_bodies or []):
            if _cancelled():
                break
            if "xml" in ct.lower():
                b_recs = self.body_extractor.extract_from_safe_xml(
                    raw_body, application=target_host, host=target_host, endpoint_path=ep_path, config=config
                )
                params.extend(b_recs)
            else:
                b_recs, b_props = self.body_extractor.extract_from_json_payload(
                    raw_body, application=target_host, host=target_host, endpoint_path=ep_path, content_type=ct, config=config
                )
                params.extend(b_recs)
                body_props.extend(b_props)

        return params, qs_structs, body_props, hc_records, gql_params, sources
