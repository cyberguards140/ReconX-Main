"""
ReconX Stage 35 — Format Detection Registry & Adapters for OpenAPI (3.0/3.1/3.2),
Swagger 2.0, JSON Schema (Draft 4/6/7/2019-09/2020-12), and Detected-Unsupported Formats.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    NormalizedComponent,
    NormalizedExternalDocs,
    NormalizedOperation,
    NormalizedParameter,
    NormalizedRequestBody,
    NormalizedResponse,
    NormalizedSecurityRequirement,
    NormalizedSecurityScheme,
    NormalizedServer,
    NormalizedSpecDocument,
    RepresentationFormat,
    SourceKind,
    SpecFormat,
    SpecFormatFamily,
    SpecValidationIssue,
    SpecValidationStatus,
    ValidationSeverity,
)
from reconx.core.api_schema.ref_resolver import BoundedRefResolver
from reconx.core.api_schema.security import (
    BoundedParseError,
    check_spec_size,
    redact_spec_secrets,
    redact_url_userinfo,
    safe_load_json_bounded,
    safe_load_yaml_bounded,
)
from reconx.core.api_schema.validator import (
    SpecValidator,
    VALID_HTTP_METHODS_OAS3,
    VALID_HTTP_METHODS_OAS32,
    VALID_HTTP_METHODS_SWAGGER2,
)


_JSON_SCHEMA_DRAFTS: Dict[str, SpecFormat] = {
    "draft-04": SpecFormat.JSON_SCHEMA_DRAFT_04,
    "draft-06": SpecFormat.JSON_SCHEMA_DRAFT_06,
    "draft-07": SpecFormat.JSON_SCHEMA_DRAFT_07,
    "2019-09": SpecFormat.JSON_SCHEMA_DRAFT_2019_09,
    "2020-12": SpecFormat.JSON_SCHEMA_DRAFT_2020_12,
}


def normalize_api_path(path: str) -> str:
    """Canonicalize API path while keeping template braces intact."""
    p = (path or "/").strip()
    if not p.startswith("/"):
        p = "/" + p
    p = re.sub(r"/+", "/", p)
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p


def _strip_sensitive_default(val: Any, param_name: str, *, redact: bool) -> Optional[str]:
    if val is None:
        return None
    s = str(val)
    if not redact:
        return s[:200]
    low = param_name.lower().replace("-", "_")
    if any(k in low for k in ("key", "token", "secret", "password", "auth", "bearer", "cookie", "session")):
        return "REDACTED" if len(s) > 4 else s
    return s[:200]


def _substitute_server_variables(url: str, variables: Dict[str, Any]) -> str:
    resolved = url
    if isinstance(variables, dict):
        for var_name, var_def in variables.items():
            if isinstance(var_def, dict) and var_def.get("default") is not None:
                resolved = resolved.replace(f"{{{var_name}}}", str(var_def["default"]))
    return resolved


def _is_external_server(server_url: str, target_host: str) -> bool:
    if not server_url or server_url.startswith("/"):
        return False
    parsed = urlsplit(server_url)
    host = (parsed.hostname or "").lower()
    t_host = urlsplit(f"https://{target_host}").hostname if "://" not in target_host else (urlsplit(target_host).hostname or "")
    t_host = (t_host or "").lower()
    if not host or not t_host:
        return False
    return host != t_host and not host.endswith(f".{t_host}")


def detect_non_structured_format(raw_text: str) -> Optional[Tuple[SpecFormatFamily, SpecFormat, str]]:
    """Detect non-JSON/YAML API specifications (GraphQL SDL, RAML, API Blueprint)."""
    stripped = raw_text.lstrip()
    if stripped.startswith("#%RAML"):
        first_line = stripped.splitlines()[0].strip()
        return SpecFormatFamily.RAML, SpecFormat.RAML, first_line
    if re.match(r"^FORMAT:\s*1A\b", stripped, re.IGNORECASE):
        return SpecFormatFamily.API_BLUEPRINT, SpecFormat.API_BLUEPRINT, "1A"
    # GraphQL SDL signatures when not JSON/YAML
    if not stripped.startswith("{") and not stripped.startswith("["):
        if re.search(r"^\s*(?:type\s+(?:Query|Mutation|Subscription)\b|schema\s*\{|input\s+\w+\s*\{)", stripped, re.MULTILINE):
            return SpecFormatFamily.GRAPHQL, SpecFormat.GRAPHQL_SDL, "graphql-sdl"
    return None


def detect_format_from_dict(
    doc: Dict[str, Any],
) -> Tuple[SpecFormatFamily, SpecFormat, Optional[str], bool, Optional[str]]:
    """
    Detect exact format family & version from parsed dict without silent version coercion.
    Returns: (family, format_enum, declared_version, is_supported, unsupported_reason)
    """
    # 1. OpenAPI 3.x+
    if "openapi" in doc:
        ver_raw = str(doc.get("openapi", "")).strip()
        if ver_raw.startswith("3.0.") or ver_raw == "3.0":
            return SpecFormatFamily.OPENAPI, SpecFormat.OPENAPI_3_0, ver_raw, True, None
        if ver_raw.startswith("3.1.") or ver_raw == "3.1":
            return SpecFormatFamily.OPENAPI, SpecFormat.OPENAPI_3_1, ver_raw, True, None
        if ver_raw.startswith("3.2.") or ver_raw == "3.2":
            return SpecFormatFamily.OPENAPI, SpecFormat.OPENAPI_3_2, ver_raw, True, None
        return (
            SpecFormatFamily.OPENAPI,
            SpecFormat.UNKNOWN,
            ver_raw or "unknown",
            False,
            f"Unsupported OpenAPI version '{ver_raw}' (supported: 3.0.x, 3.1.x, 3.2.x).",
        )

    # 2. Swagger
    if "swagger" in doc:
        ver_raw = str(doc.get("swagger", "")).strip()
        if ver_raw.startswith("2.") or ver_raw == "2":
            return SpecFormatFamily.SWAGGER, SpecFormat.SWAGGER_2_0, ver_raw, True, None
        return (
            SpecFormatFamily.SWAGGER,
            SpecFormat.UNKNOWN,
            ver_raw or "unknown",
            False,
            f"Unsupported Swagger version '{ver_raw}' (only Swagger 2.0 is supported).",
        )

    # 3. AsyncAPI (explicitly detected, not coerced)
    if "asyncapi" in doc:
        ver_raw = str(doc.get("asyncapi", "")).strip()
        return (
            SpecFormatFamily.ASYNCAPI,
            SpecFormat.ASYNCAPI,
            ver_raw or None,
            False,
            f"AsyncAPI specification ({ver_raw}) detected; classified separately as unsupported for REST operation extraction.",
        )

    # 4. Postman / Insomnia collections
    info = doc.get("info") if isinstance(doc.get("info"), dict) else {}
    info_schema = str(info.get("schema", "")).lower()
    if "_postman_id" in doc or "_postman_id" in info or "getpostman.com" in info_schema:
        return (
            SpecFormatFamily.POSTMAN,
            SpecFormat.POSTMAN_COLLECTION,
            info_schema or "postman",
            False,
            "Postman Collection detected; classified as external collection format (not OpenAPI/Swagger).",
        )
    if doc.get("_type") == "export" and "__export_format" in doc:
        return (
            SpecFormatFamily.INSOMNIA,
            SpecFormat.INSOMNIA_EXPORT,
            str(doc.get("__export_format")),
            False,
            "Insomnia export detected; classified as external collection format (not OpenAPI/Swagger).",
        )

    # 5. Standalone JSON Schema
    schema_uri = str(doc.get("$schema", "")).strip()
    if schema_uri:
        low_uri = schema_uri.lower()
        for key, fmt in _JSON_SCHEMA_DRAFTS.items():
            if key in low_uri:
                return SpecFormatFamily.JSON_SCHEMA, fmt, schema_uri, True, None
        return SpecFormatFamily.JSON_SCHEMA, SpecFormat.JSON_SCHEMA_UNKNOWN, schema_uri, True, None

    if any(k in doc for k in ("$defs", "definitions")) or (
        isinstance(doc.get("properties"), dict) and doc.get("type") in ("object", "array", "string", "integer", "number", "boolean")
    ):
        return SpecFormatFamily.JSON_SCHEMA, SpecFormat.JSON_SCHEMA_UNKNOWN, None, True, None

    return SpecFormatFamily.UNKNOWN, SpecFormat.UNKNOWN, None, False, "Document did not match OpenAPI, Swagger 2.0, JSON Schema, or recognized schema markers."


def _summarize_schema_obj(
    obj: Any,
    raw_doc: Dict[str, Any],
    resolver: BoundedRefResolver,
    *,
    resolve_internal: bool,
) -> Tuple[Optional[str], List[str], List[str], Optional[str], Dict[str, Any], Optional[str]]:
    """
    Extract normalized metadata from a JSON Schema / OpenAPI Schema Object.
    Returns: (schema_ref, schema_type, required_fields, property_names, composition_kind, summary_dict, resolved_ref)
    Wait -> returns: (schema_ref, schema_type, required_fields, property_names, summary_dict, composition_kind)
    """
    if not isinstance(obj, dict):
        return None, None, [], [], {}, None

    raw_ref = obj.get("$ref") if isinstance(obj.get("$ref"), str) else None
    resolved_obj, _ = resolver.resolve_object(raw_doc, obj, resolve_internal=resolve_internal)
    if not isinstance(resolved_obj, dict):
        resolved_obj = obj

    comp_kind: Optional[str] = None
    for ck in ("allOf", "anyOf", "oneOf", "not"):
        if ck in resolved_obj:
            comp_kind = ck
            break

    stype_raw = resolved_obj.get("type")
    if isinstance(stype_raw, list):
        schema_type = "|".join(str(x) for x in stype_raw)
    elif stype_raw is not None:
        schema_type = str(stype_raw)
    elif comp_kind:
        schema_type = comp_kind
    else:
        schema_type = None

    req_fields = [str(f) for f in (resolved_obj.get("required") or []) if isinstance(f, (str, int))]
    props = resolved_obj.get("properties") if isinstance(resolved_obj.get("properties"), dict) else {}
    prop_names = [str(k) for k in list(props.keys())[:200]]

    # Gather properties from allOf members safely
    if comp_kind == "allOf" and isinstance(resolved_obj.get("allOf"), list):
        for sub in resolved_obj["allOf"][:20]:
            sub_res, _ = resolver.resolve_object(raw_doc, sub, resolve_internal=resolve_internal)
            if isinstance(sub_res, dict):
                if isinstance(sub_res.get("required"), list):
                    for f in sub_res["required"]:
                        if str(f) not in req_fields:
                            req_fields.append(str(f))
                if isinstance(sub_res.get("properties"), dict):
                    for pk in sub_res["properties"]:
                        if str(pk) not in prop_names:
                            prop_names.append(str(pk))

    summary: Dict[str, Any] = {
        "type": schema_type,
        "format": resolved_obj.get("format"),
        "required": req_fields,
        "properties": {
            str(k): (
                {
                    "type": v.get("type") if isinstance(v, dict) else None,
                    "format": v.get("format") if isinstance(v, dict) else None,
                    "$ref": v.get("$ref") if isinstance(v, dict) else None,
                }
            )
            for k, v in list(props.items())[:100]
        },
        "composition": comp_kind,
    }
    return raw_ref, schema_type, req_fields, prop_names, summary, comp_kind


class SpecParserEngine:
    """Orchestrates bounded parsing, format detection, normalization, ref resolution, and validation."""

    def __init__(self) -> None:
        self.validator = SpecValidator()

    def parse_raw(
        self,
        raw_text: str,
        *,
        target: str = "local",
        source_kind: SourceKind = SourceKind.INLINE,
        source_location: str = "inline",
        canonical_url: Optional[str] = None,
        config: Optional[ApiSchemaConfig] = None,
        representation_hint: Optional[RepresentationFormat] = None,
    ) -> NormalizedSpecDocument:
        cfg = config or ApiSchemaConfig()
        check_spec_size(raw_text, cfg.max_spec_size_bytes)

        # Normalize SHA over raw bytes before redaction vs redacted text
        clean_loc, _ = redact_url_userinfo(source_location)
        clean_url, _ = redact_url_userinfo(canonical_url) if canonical_url else (None, 0)

        # 1. Detect non-JSON/YAML formats early (GraphQL SDL, RAML, API Blueprint)
        non_struct = detect_non_structured_format(raw_text)
        if non_struct is not None:
            fam, fmt, ver = non_struct
            sha = hashlib.sha256(raw_text.encode("utf-8", errors="replace")).hexdigest()
            return NormalizedSpecDocument(
                target=target,
                format_family=fam,
                declared_version=ver,
                detected_format=fmt,
                representation=RepresentationFormat.SDL,
                source_kind=source_kind,
                source_location=clean_loc,
                canonical_url=clean_url,
                content_sha256=sha,
                validation_status=SpecValidationStatus.UNSUPPORTED_FORMAT,
                is_supported=False,
                validation_issues=[
                    SpecValidationIssue(
                        severity=ValidationSeverity.INFO,
                        code="DETECTED_UNSUPPORTED_FORMAT",
                        message=f"Detected non-OpenAPI format '{fmt.value}' ({ver}); recorded without coercion.",
                        pointer="#",
                    )
                ],
                raw_redacted_text=raw_text[: cfg.max_spec_size_bytes],
            )

        # 2. Structured parse (JSON first if hint or starts with {/[, else YAML SafeLoader if enabled)
        parsed_obj: Any = None
        rep = RepresentationFormat.UNKNOWN
        trimmed = raw_text.lstrip()
        looks_json = representation_hint == RepresentationFormat.JSON or trimmed.startswith("{") or trimmed.startswith("[")

        if looks_json:
            try:
                parsed_obj = safe_load_json_bounded(raw_text, max_depth=cfg.max_yaml_depth, max_nodes=cfg.max_yaml_nodes)
                rep = RepresentationFormat.JSON
            except BoundedParseError as json_err:
                if not cfg.enable_yaml_parsing:
                    raise json_err
                # Fall through to YAML only if representation wasn't strictly JSON
                if representation_hint == RepresentationFormat.JSON:
                    raise json_err

        if parsed_obj is None:
            if not cfg.enable_yaml_parsing:
                raise BoundedParseError("YAML parsing is explicitly disabled and input is not valid JSON.")
            parsed_obj = safe_load_yaml_bounded(raw_text, max_depth=cfg.max_yaml_depth, max_nodes=cfg.max_yaml_nodes)
            rep = RepresentationFormat.YAML

        if not isinstance(parsed_obj, dict):
            sha = hashlib.sha256(raw_text.encode("utf-8", errors="replace")).hexdigest()
            return NormalizedSpecDocument(
                target=target,
                format_family=SpecFormatFamily.UNKNOWN,
                detected_format=SpecFormat.UNKNOWN,
                representation=rep,
                source_kind=source_kind,
                source_location=clean_loc,
                canonical_url=clean_url,
                content_sha256=sha,
                validation_status=SpecValidationStatus.INVALID,
                is_supported=False,
                validation_issues=[
                    SpecValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="ROOT_NOT_MAPPING",
                        message="Parsed document root is not a JSON/YAML object.",
                        pointer="#",
                    )
                ],
                raw_redacted_text="",
            )

        # 3. Redact embedded secrets prior to storage/digest
        redact_on = True if cfg.enable_secret_redaction is None else bool(cfg.enable_secret_redaction)
        sanitized_doc, redaction_count = redact_spec_secrets(parsed_obj, enabled=redact_on)
        redacted_text = json.dumps(sanitized_doc, indent=2, sort_keys=False, default=str)
        content_sha = hashlib.sha256(redacted_text.encode("utf-8")).hexdigest()

        # 4. Detect format & respect toggle gates
        fam, fmt, declared_ver, supported, unsup_reason = detect_format_from_dict(sanitized_doc)

        if fmt == SpecFormat.SWAGGER_2_0 and cfg.enable_swagger2 is False:
            supported, unsup_reason = False, "Swagger 2.0 adapter is explicitly disabled."
        elif fmt == SpecFormat.OPENAPI_3_1 and cfg.enable_openapi31 is False:
            supported, unsup_reason = False, "OpenAPI 3.1.x support is explicitly disabled."
        elif fmt == SpecFormat.OPENAPI_3_2 and cfg.enable_openapi32 is False:
            supported, unsup_reason = False, "OpenAPI 3.2.x support is explicitly disabled."
        elif fam == SpecFormatFamily.JSON_SCHEMA and cfg.enable_json_schema is False:
            supported, unsup_reason = False, "JSON Schema adapter is explicitly disabled."

        spec = NormalizedSpecDocument(
            target=target,
            format_family=fam,
            declared_version=declared_ver,
            detected_format=fmt,
            representation=rep,
            source_kind=source_kind,
            source_location=clean_loc,
            canonical_url=clean_url,
            content_sha256=content_sha,
            is_supported=supported,
            redacted_secrets_count=redaction_count,
            raw_redacted_text=redacted_text,
        )

        if not supported:
            spec.validation_status = (
                SpecValidationStatus.UNSUPPORTED_VERSION
                if fam in (SpecFormatFamily.OPENAPI, SpecFormatFamily.SWAGGER) and fmt == SpecFormat.UNKNOWN
                else SpecValidationStatus.UNSUPPORTED_FORMAT
            )
            spec.validation_issues.append(
                SpecValidationIssue(
                    severity=ValidationSeverity.ERROR if fam == SpecFormatFamily.UNKNOWN else ValidationSeverity.INFO,
                    code="UNSUPPORTED_OR_EXTERNAL_FORMAT",
                    message=unsup_reason or "Format is unsupported for OpenAPI/Swagger operation normalization.",
                    pointer="#",
                )
            )
            return spec

        # 5. $ref Analysis
        resolve_internal = True if cfg.enable_internal_ref_resolution is None else bool(cfg.enable_internal_ref_resolution)
        resolver = BoundedRefResolver(max_depth=cfg.max_ref_depth, max_expansions=cfg.max_ref_expansions)
        ref_records, ref_hits = resolver.analyze_document_refs(sanitized_doc, resolve_internal=resolve_internal)
        spec.references = ref_records

        # 6. Dispatch normalization adapter
        if fam == SpecFormatFamily.OPENAPI:
            self._normalize_openapi3(spec, sanitized_doc, resolver, resolve_internal, cfg, ref_hits)
        elif fam == SpecFormatFamily.SWAGGER:
            self._normalize_swagger2(spec, sanitized_doc, resolver, resolve_internal, cfg, ref_hits)
        elif fam == SpecFormatFamily.JSON_SCHEMA:
            self._normalize_json_schema(spec, sanitized_doc, resolver, resolve_internal, ref_hits)

        # 7. Structural validation if enabled (or mark NOT_VALIDATED explicitly)
        if cfg.enable_validation is False:
            spec.validation_status = SpecValidationStatus.NOT_VALIDATED
        else:
            self.validator.validate(spec, sanitized_doc)

        return spec

    def _populate_info_and_tags(self, spec: NormalizedSpecDocument, doc: Dict[str, Any]) -> None:
        info = doc.get("info") if isinstance(doc.get("info"), dict) else {}
        spec.title = str(info["title"]) if info.get("title") is not None else None
        spec.api_version = str(info["version"]) if info.get("version") is not None else None
        spec.description = str(info["description"]) if info.get("description") is not None else None
        spec.terms_of_service = str(info["termsOfService"]) if info.get("termsOfService") is not None else None
        if isinstance(info.get("contact"), dict):
            spec.contact = dict(info["contact"])
        if isinstance(info.get("license"), dict):
            spec.license_info = dict(info["license"])
        if isinstance(doc.get("tags"), list):
            spec.tags = [t for t in doc["tags"] if isinstance(t, dict)]
        ext = doc.get("externalDocs")
        if isinstance(ext, dict) and isinstance(ext.get("url"), str):
            u, _ = redact_url_userinfo(ext["url"])
            spec.external_docs = NormalizedExternalDocs(url=u, description=ext.get("description"))

    @staticmethod
    def _extract_security_reqs(sec_list: Any) -> List[NormalizedSecurityRequirement]:
        out: List[NormalizedSecurityRequirement] = []
        if not isinstance(sec_list, list):
            return out
        for item in sec_list:
            if not isinstance(item, dict):
                continue
            for sname, scopes in item.items():
                out.append(
                    NormalizedSecurityRequirement(
                        scheme_name=str(sname),
                        scopes=[str(sc) for sc in scopes] if isinstance(scopes, list) else [],
                    )
                )
        return out

    def _normalize_openapi3(
        self,
        spec: NormalizedSpecDocument,
        doc: Dict[str, Any],
        resolver: BoundedRefResolver,
        resolve_internal: bool,
        cfg: ApiSchemaConfig,
        ref_hits: Dict[str, int],
    ) -> None:
        self._populate_info_and_tags(spec, doc)

        # Servers
        servers_raw = doc.get("servers") if isinstance(doc.get("servers"), list) else []
        for s_raw in servers_raw:
            if not isinstance(s_raw, dict) or not s_raw.get("url"):
                continue
            raw_url, _ = redact_url_userinfo(str(s_raw["url"]))
            vars_dict = s_raw.get("variables") if isinstance(s_raw.get("variables"), dict) else {}
            resolved_url = _substitute_server_variables(raw_url, vars_dict)
            if _is_external_server(resolved_url, spec.target) and cfg.include_external_servers is False:
                spec.validation_issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.INFO,
                        code="EXTERNAL_SERVER_OMITTED",
                        message=f"External server URL '{resolved_url}' omitted because include_external_servers is OFF.",
                        pointer="#/servers",
                        section="servers",
                    )
                )
                continue
            spec.servers.append(
                NormalizedServer(
                    url=raw_url,
                    description=s_raw.get("description"),
                    resolved_base_url=resolved_url,
                    variables=vars_dict,
                    is_relative=resolved_url.startswith("/"),
                )
            )

        spec.global_security = self._extract_security_reqs(doc.get("security"))

        # Components
        comps = doc.get("components") if isinstance(doc.get("components"), dict) else {}
        sec_schemes_raw = comps.get("securitySchemes") if isinstance(comps.get("securitySchemes"), dict) else {}
        global_scheme_names = {g.scheme_name for g in spec.global_security}
        for sname, sdef_raw in sec_schemes_raw.items():
            sdef, _ = resolver.resolve_object(doc, sdef_raw, resolve_internal=resolve_internal)
            if not isinstance(sdef, dict):
                continue
            flows = sdef.get("flows") if isinstance(sdef.get("flows"), dict) else {}
            scopes: List[str] = []
            for fdata in flows.values():
                if isinstance(fdata, dict) and isinstance(fdata.get("scopes"), dict):
                    for sc in fdata["scopes"]:
                        if str(sc) not in scopes:
                            scopes.append(str(sc))
            spec.security_schemes.append(
                NormalizedSecurityScheme(
                    scheme_name=str(sname),
                    scheme_type=str(sdef.get("type", "unknown")),
                    http_scheme=sdef.get("scheme"),
                    bearer_format=sdef.get("bearerFormat"),
                    api_key_name=sdef.get("name"),
                    api_key_in=sdef.get("in"),
                    flows=flows,
                    open_id_connect_url=sdef.get("openIdConnectUrl"),
                    scopes=scopes,
                    is_global=str(sname) in global_scheme_names,
                    description=sdef.get("description"),
                )
            )

        component_sections = {
            "schemas": "schema",
            "parameters": "parameter",
            "responses": "response",
            "requestBodies": "requestBody",
            "headers": "header",
            "examples": "example",
            "links": "link",
            "callbacks": "callback",
            "pathItems": "pathItem",
        }
        for sec_key, kind_lbl in component_sections.items():
            sec_map = comps.get(sec_key)
            if not isinstance(sec_map, dict):
                continue
            for cname, cobj_raw in sec_map.items():
                ptr = f"#/components/{sec_key}/{cname}"
                _, stype, reqs, _, summary, comp_kind = _summarize_schema_obj(
                    cobj_raw, doc, resolver, resolve_internal=resolve_internal
                )
                desc = cobj_raw.get("description") if isinstance(cobj_raw, dict) else None
                spec.components.append(
                    NormalizedComponent(
                        component_kind=kind_lbl,
                        name=str(cname),
                        json_pointer=ptr,
                        schema_type=stype,
                        required_fields=reqs,
                        properties=summary.get("properties", {}),
                        composition_kind=comp_kind,
                        referenced_count=ref_hits.get(ptr, 0),
                        description=desc,
                    )
                )

        # Paths + OAS 3.1 webhooks
        valid_methods = VALID_HTTP_METHODS_OAS32 if (spec.declared_version or "").startswith("3.2") else VALID_HTTP_METHODS_OAS3
        redact_on = True if cfg.enable_secret_redaction is None else bool(cfg.enable_secret_redaction)
        order = 0

        def _process_path_entries(mapping: Any, is_webhook: bool = False) -> None:
            nonlocal order
            if not isinstance(mapping, dict):
                return
            for raw_path, raw_item in mapping.items():
                path_item, _ = resolver.resolve_object(doc, raw_item, resolve_internal=resolve_internal)
                if not isinstance(path_item, dict):
                    spec.unparsed_sections.append(f"{'webhooks' if is_webhook else 'paths'}:{raw_path}")
                    continue

                path_level_params = path_item.get("parameters") if isinstance(path_item.get("parameters"), list) else []
                path_level_servers = path_item.get("servers") if isinstance(path_item.get("servers"), list) else []
                canonical_p = f"/webhooks/{str(raw_path).lstrip('/')}" if is_webhook else normalize_api_path(str(raw_path))

                # Collect method entries including OpenAPI 3.2 additionalOperations if present
                op_entries: List[Tuple[str, Any]] = []
                for k, v in path_item.items():
                    if k.upper() in valid_methods and isinstance(v, dict):
                        op_entries.append((k.upper(), v))
                if (spec.declared_version or "").startswith("3.2") and isinstance(path_item.get("additionalOperations"), dict):
                    for ak, av in path_item["additionalOperations"].items():
                        if isinstance(av, dict):
                            op_entries.append((str(ak).upper(), av))

                for method_upper, op_raw in op_entries:
                    order += 1
                    merged_params_map: Dict[Tuple[str, str], NormalizedParameter] = {}
                    for p_list in (path_level_params, op_raw.get("parameters") or []):
                        if not isinstance(p_list, list):
                            continue
                        for p_item_raw in p_list:
                            p_item, p_ref = resolver.resolve_object(doc, p_item_raw, resolve_internal=resolve_internal)
                            if not isinstance(p_item, dict) or not p_item.get("name"):
                                continue
                            pname = str(p_item["name"])
                            ploc = str(p_item.get("in", "query"))
                            pschema = p_item.get("schema") if isinstance(p_item.get("schema"), dict) else {}
                            sref, stype, _, _, _, _ = _summarize_schema_obj(
                                pschema, doc, resolver, resolve_internal=resolve_internal
                            )
                            merged_params_map[(pname, ploc)] = NormalizedParameter(
                                name=pname,
                                location=ploc,
                                required=bool(p_item.get("required", False)),
                                deprecated=bool(p_item.get("deprecated", False)),
                                schema_type=stype,
                                schema_format=pschema.get("format") if isinstance(pschema, dict) else None,
                                enum_values=list(pschema.get("enum", []))[:50] if isinstance(pschema.get("enum"), list) else [],
                                default_value_redacted=_strip_sensitive_default(
                                    pschema.get("default") if isinstance(pschema, dict) else p_item.get("example"),
                                    pname,
                                    redact=redact_on,
                                ),
                                pattern=pschema.get("pattern") if isinstance(pschema, dict) else None,
                                description=p_item.get("description"),
                                schema_ref=sref or p_ref,
                                is_sensitive_name=any(w in pname.lower() for w in ("key", "token", "secret", "auth", "pass")),
                            )

                    # RequestBody
                    req_bodies: List[NormalizedRequestBody] = []
                    rb_raw = op_raw.get("requestBody")
                    if rb_raw is not None:
                        rb_obj, rb_ref = resolver.resolve_object(doc, rb_raw, resolve_internal=resolve_internal)
                        if isinstance(rb_obj, dict):
                            rb_req = bool(rb_obj.get("required", False))
                            rb_desc = rb_obj.get("description")
                            content = rb_obj.get("content") if isinstance(rb_obj.get("content"), dict) else {}
                            for ctype, media_obj in content.items():
                                s_obj = media_obj.get("schema") if isinstance(media_obj, dict) else {}
                                s_ref, s_type, req_f, prop_names, summary, _ = _summarize_schema_obj(
                                    s_obj, doc, resolver, resolve_internal=resolve_internal
                                )
                                req_bodies.append(
                                    NormalizedRequestBody(
                                        content_type=str(ctype),
                                        required=rb_req,
                                        schema_ref=s_ref or rb_ref,
                                        schema_type=s_type,
                                        required_fields=req_f,
                                        property_names=prop_names,
                                        field_count=len(prop_names),
                                        schema_summary=summary,
                                        description=rb_desc,
                                    )
                                )

                    # Responses
                    responses: List[NormalizedResponse] = []
                    resp_map = op_raw.get("responses") if isinstance(op_raw.get("responses"), dict) else {}
                    for scode, robj_raw in resp_map.items():
                        robj, rref = resolver.resolve_object(doc, robj_raw, resolve_internal=resolve_internal)
                        if not isinstance(robj, dict):
                            continue
                        headers_list = list(robj["headers"].keys()) if isinstance(robj.get("headers"), dict) else []
                        r_content = robj.get("content") if isinstance(robj.get("content"), dict) else {}
                        if r_content:
                            for rct, rmedia in r_content.items():
                                r_schema = rmedia.get("schema") if isinstance(rmedia, dict) else {}
                                r_sref, _, _, _, r_summary, _ = _summarize_schema_obj(
                                    r_schema, doc, resolver, resolve_internal=resolve_internal
                                )
                                responses.append(
                                    NormalizedResponse(
                                        status_code=str(scode),
                                        content_type=str(rct),
                                        description=robj.get("description"),
                                        schema_ref=r_sref or rref,
                                        schema_summary=r_summary,
                                        headers=[str(h) for h in headers_list],
                                    )
                                )
                        else:
                            responses.append(
                                NormalizedResponse(
                                    status_code=str(scode),
                                    description=robj.get("description"),
                                    schema_ref=rref,
                                    headers=[str(h) for h in headers_list],
                                )
                            )

                    # Security inheritance: explicit security overrides global (including security: [])
                    inherited = False
                    if "security" in op_raw:
                        sec_reqs = self._extract_security_reqs(op_raw.get("security"))
                    else:
                        sec_reqs = list(spec.global_security)
                        inherited = len(sec_reqs) > 0

                    op_servers: List[NormalizedServer] = []
                    src_srv_list = op_raw.get("servers") if isinstance(op_raw.get("servers"), list) else path_level_servers
                    for srv in src_srv_list:
                        if isinstance(srv, dict) and srv.get("url"):
                            su, _ = redact_url_userinfo(str(srv["url"]))
                            op_servers.append(NormalizedServer(url=su, resolved_base_url=su, description=srv.get("description")))

                    base_url = (
                        op_servers[0].resolved_base_url
                        if op_servers
                        else (spec.servers[0].resolved_base_url if spec.servers else None)
                    )
                    op_ext = op_raw.get("externalDocs")
                    op_ext_obj = (
                        NormalizedExternalDocs(url=redact_url_userinfo(op_ext["url"])[0], description=op_ext.get("description"))
                        if isinstance(op_ext, dict) and isinstance(op_ext.get("url"), str)
                        else None
                    )

                    spec.operations.append(
                        NormalizedOperation(
                            spec_id=spec.spec_id,
                            operation_id=op_raw.get("operationId"),
                            path=str(raw_path),
                            normalized_path=canonical_p,
                            http_method=method_upper,
                            base_url=base_url,
                            summary=op_raw.get("summary"),
                            description=op_raw.get("description"),
                            tags=[str(t) for t in op_raw.get("tags", [])] if isinstance(op_raw.get("tags"), list) else [],
                            deprecated=bool(op_raw.get("deprecated", False)),
                            consumes=[rb.content_type for rb in req_bodies],
                            produces=list({r.content_type for r in responses if r.content_type}),
                            parameters=list(merged_params_map.values()),
                            request_bodies=req_bodies,
                            responses=responses,
                            security_requirements=sec_reqs,
                            security_inherited_from_global=inherited,
                            external_docs=op_ext_obj,
                            servers=op_servers,
                            source_order=order,
                        )
                    )

        _process_path_entries(doc.get("paths"), is_webhook=False)
        if spec.detected_format in (SpecFormat.OPENAPI_3_1, SpecFormat.OPENAPI_3_2) and "webhooks" in doc:
            _process_path_entries(doc.get("webhooks"), is_webhook=True)

    def _normalize_swagger2(
        self,
        spec: NormalizedSpecDocument,
        doc: Dict[str, Any],
        resolver: BoundedRefResolver,
        resolve_internal: bool,
        cfg: ApiSchemaConfig,
        ref_hits: Dict[str, int],
    ) -> None:
        self._populate_info_and_tags(spec, doc)

        host = str(doc.get("host") or "").strip()
        base_path = str(doc.get("basePath") or "").strip()
        schemes = [str(s).lower() for s in doc.get("schemes", [])] if isinstance(doc.get("schemes"), list) else []
        global_consumes = [str(c) for c in doc.get("consumes", [])] if isinstance(doc.get("consumes"), list) else []
        global_produces = [str(p) for p in doc.get("produces", [])] if isinstance(doc.get("produces"), list) else []

        spec.swagger_legacy_metadata = {
            "host": host or None,
            "basePath": base_path or None,
            "schemes": schemes,
            "consumes": global_consumes,
            "produces": global_produces,
        }

        if host:
            scheme_candidates = schemes or ["https"]
            for sch in scheme_candidates:
                clean_bp = f"/{base_path.strip('/')}" if base_path and base_path != "/" else ""
                srv_url = f"{sch}://{host}{clean_bp}"
                if _is_external_server(srv_url, spec.target) and cfg.include_external_servers is False:
                    continue
                spec.servers.append(
                    NormalizedServer(
                        url=srv_url,
                        resolved_base_url=srv_url,
                        description="Synthesized from Swagger 2.0 schemes/host/basePath",
                        is_relative=False,
                    )
                )
        elif base_path:
            clean_bp = f"/{base_path.lstrip('/')}"
            spec.servers.append(NormalizedServer(url=clean_bp, resolved_base_url=clean_bp, is_relative=True))

        spec.global_security = self._extract_security_reqs(doc.get("security"))
        global_sec_names = {g.scheme_name for g in spec.global_security}

        sec_defs = doc.get("securityDefinitions") if isinstance(doc.get("securityDefinitions"), dict) else {}
        for sname, sdef_raw in sec_defs.items():
            if not isinstance(sdef_raw, dict):
                continue
            raw_type = str(sdef_raw.get("type", "unknown"))
            norm_type = "http" if raw_type == "basic" else raw_type
            scopes_map = sdef_raw.get("scopes") if isinstance(sdef_raw.get("scopes"), dict) else {}
            flows: Dict[str, Any] = {}
            if raw_type == "oauth2":
                flows = {
                    str(sdef_raw.get("flow", "implicit")): {
                        "authorizationUrl": sdef_raw.get("authorizationUrl"),
                        "tokenUrl": sdef_raw.get("tokenUrl"),
                        "scopes": scopes_map,
                    }
                }
            spec.security_schemes.append(
                NormalizedSecurityScheme(
                    scheme_name=str(sname),
                    scheme_type=norm_type,
                    http_scheme="basic" if raw_type == "basic" else None,
                    api_key_name=sdef_raw.get("name"),
                    api_key_in=sdef_raw.get("in"),
                    flows=flows,
                    scopes=list(scopes_map.keys()),
                    is_global=str(sname) in global_sec_names,
                    description=sdef_raw.get("description"),
                )
            )

        for section_key, kind_lbl in (("definitions", "schema"), ("parameters", "parameter"), ("responses", "response")):
            sec_map = doc.get(section_key)
            if not isinstance(sec_map, dict):
                continue
            for cname, cobj in sec_map.items():
                ptr = f"#/{section_key}/{cname}"
                _, stype, reqs, _, summary, comp_kind = _summarize_schema_obj(
                    cobj, doc, resolver, resolve_internal=resolve_internal
                )
                spec.components.append(
                    NormalizedComponent(
                        component_kind=kind_lbl,
                        name=str(cname),
                        json_pointer=ptr,
                        schema_type=stype,
                        required_fields=reqs,
                        properties=summary.get("properties", {}),
                        composition_kind=comp_kind,
                        referenced_count=ref_hits.get(ptr, 0),
                        description=cobj.get("description") if isinstance(cobj, dict) else None,
                    )
                )

        paths = doc.get("paths") if isinstance(doc.get("paths"), dict) else {}
        redact_on = True if cfg.enable_secret_redaction is None else bool(cfg.enable_secret_redaction)
        order = 0
        for raw_path, raw_item in paths.items():
            path_item, _ = resolver.resolve_object(doc, raw_item, resolve_internal=resolve_internal)
            if not isinstance(path_item, dict):
                continue
            path_params = path_item.get("parameters") if isinstance(path_item.get("parameters"), list) else []
            prefix = base_path.rstrip("/") if base_path and base_path != "/" else ""
            full_path = f"{prefix}/{str(raw_path).lstrip('/')}" if prefix else str(raw_path)
            canonical_p = normalize_api_path(full_path)

            for method_key, op_raw in path_item.items():
                if method_key.upper() not in VALID_HTTP_METHODS_SWAGGER2 or not isinstance(op_raw, dict):
                    continue
                order += 1
                op_consumes = [str(c) for c in op_raw.get("consumes", global_consumes)] if isinstance(op_raw.get("consumes", global_consumes), list) else global_consumes
                op_produces = [str(p) for p in op_raw.get("produces", global_produces)] if isinstance(op_raw.get("produces", global_produces), list) else global_produces

                params_map: Dict[Tuple[str, str], NormalizedParameter] = {}
                req_bodies: List[NormalizedRequestBody] = []
                form_props: List[str] = []
                form_req: List[str] = []

                for p_list in (path_params, op_raw.get("parameters") or []):
                    if not isinstance(p_list, list):
                        continue
                    for p_raw in p_list:
                        p_obj, p_ref = resolver.resolve_object(doc, p_raw, resolve_internal=resolve_internal)
                        if not isinstance(p_obj, dict) or not p_obj.get("name"):
                            continue
                        pname = str(p_obj["name"])
                        ploc = str(p_obj.get("in", "query"))
                        if ploc == "body":
                            s_obj = p_obj.get("schema") if isinstance(p_obj.get("schema"), dict) else {}
                            sref, stype, req_f, prop_names, summary, _ = _summarize_schema_obj(
                                s_obj, doc, resolver, resolve_internal=resolve_internal
                            )
                            cts = op_consumes or ["application/json"]
                            for ct in cts:
                                req_bodies.append(
                                    NormalizedRequestBody(
                                        content_type=ct,
                                        required=bool(p_obj.get("required", False)),
                                        schema_ref=sref or p_ref,
                                        schema_type=stype,
                                        required_fields=req_f,
                                        property_names=prop_names,
                                        field_count=len(prop_names),
                                        schema_summary=summary,
                                        description=p_obj.get("description"),
                                    )
                                )
                        else:
                            if ploc == "formData":
                                form_props.append(pname)
                                if p_obj.get("required"):
                                    form_req.append(pname)
                            params_map[(pname, ploc)] = NormalizedParameter(
                                name=pname,
                                location=ploc,
                                required=bool(p_obj.get("required", False)),
                                schema_type=p_obj.get("type"),
                                schema_format=p_obj.get("format"),
                                enum_values=list(p_obj.get("enum", []))[:50] if isinstance(p_obj.get("enum"), list) else [],
                                default_value_redacted=_strip_sensitive_default(p_obj.get("default"), pname, redact=redact_on),
                                pattern=p_obj.get("pattern"),
                                description=p_obj.get("description"),
                                schema_ref=p_ref,
                                is_sensitive_name=any(w in pname.lower() for w in ("key", "token", "secret", "auth", "pass")),
                            )

                if form_props:
                    ct_form = op_consumes[0] if op_consumes else "application/x-www-form-urlencoded"
                    req_bodies.append(
                        NormalizedRequestBody(
                            content_type=ct_form,
                            required=bool(form_req),
                            schema_type="object",
                            required_fields=form_req,
                            property_names=form_props,
                            field_count=len(form_props),
                        )
                    )

                responses: List[NormalizedResponse] = []
                resp_map = op_raw.get("responses") if isinstance(op_raw.get("responses"), dict) else {}
                for scode, robj_raw in resp_map.items():
                    robj, rref = resolver.resolve_object(doc, robj_raw, resolve_internal=resolve_internal)
                    if not isinstance(robj, dict):
                        continue
                    r_schema = robj.get("schema") if isinstance(robj.get("schema"), dict) else {}
                    r_sref, _, _, _, r_summary, _ = _summarize_schema_obj(
                        r_schema, doc, resolver, resolve_internal=resolve_internal
                    )
                    headers_list = list(robj["headers"].keys()) if isinstance(robj.get("headers"), dict) else []
                    responses.append(
                        NormalizedResponse(
                            status_code=str(scode),
                            content_type=op_produces[0] if op_produces else None,
                            description=robj.get("description"),
                            schema_ref=r_sref or rref,
                            schema_summary=r_summary,
                            headers=[str(h) for h in headers_list],
                        )
                    )

                inherited = False
                if "security" in op_raw:
                    sec_reqs = self._extract_security_reqs(op_raw.get("security"))
                else:
                    sec_reqs = list(spec.global_security)
                    inherited = len(sec_reqs) > 0

                spec.operations.append(
                    NormalizedOperation(
                        spec_id=spec.spec_id,
                        operation_id=op_raw.get("operationId"),
                        path=str(raw_path),
                        normalized_path=canonical_p,
                        http_method=method_key.upper(),
                        base_url=spec.servers[0].resolved_base_url if spec.servers else None,
                        summary=op_raw.get("summary"),
                        description=op_raw.get("description"),
                        tags=[str(t) for t in op_raw.get("tags", [])] if isinstance(op_raw.get("tags"), list) else [],
                        deprecated=bool(op_raw.get("deprecated", False)),
                        consumes=op_consumes,
                        produces=op_produces,
                        parameters=list(params_map.values()),
                        request_bodies=req_bodies,
                        responses=responses,
                        security_requirements=sec_reqs,
                        security_inherited_from_global=inherited,
                        source_order=order,
                    )
                )

    def _normalize_json_schema(
        self,
        spec: NormalizedSpecDocument,
        doc: Dict[str, Any],
        resolver: BoundedRefResolver,
        resolve_internal: bool,
        ref_hits: Dict[str, int],
    ) -> None:
        spec.title = str(doc.get("title")) if doc.get("title") is not None else None
        spec.description = str(doc.get("description")) if doc.get("description") is not None else None
        schema_id = doc.get("$id") or doc.get("id")
        spec.json_schema_metadata = {
            "schema_uri": doc.get("$schema"),
            "schema_id": schema_id,
            "type": doc.get("type"),
        }

        # Root schema as component
        _, stype, reqs, _, summary, comp_kind = _summarize_schema_obj(
            doc, doc, resolver, resolve_internal=resolve_internal
        )
        root_name = spec.title or str(schema_id or "RootSchema")
        spec.components.append(
            NormalizedComponent(
                component_kind="root_json_schema",
                name=root_name,
                json_pointer="#",
                schema_type=stype,
                required_fields=reqs,
                properties=summary.get("properties", {}),
                composition_kind=comp_kind,
                referenced_count=ref_hits.get("#", 0),
                description=spec.description,
            )
        )

        # $defs (2019-09 / 2020-12) and definitions (Draft 4/6/7)
        for def_key in ("$defs", "definitions"):
            defs_map = doc.get(def_key)
            if not isinstance(defs_map, dict):
                continue
            for cname, cobj in defs_map.items():
                ptr = f"#/{def_key}/{cname}"
                _, c_stype, c_reqs, _, c_summary, c_comp = _summarize_schema_obj(
                    cobj, doc, resolver, resolve_internal=resolve_internal
                )
                spec.components.append(
                    NormalizedComponent(
                        component_kind="json_schema_definition",
                        name=str(cname),
                        json_pointer=ptr,
                        schema_type=c_stype,
                        required_fields=c_reqs,
                        properties=c_summary.get("properties", {}),
                        composition_kind=c_comp,
                        referenced_count=ref_hits.get(ptr, 0),
                        description=cobj.get("description") if isinstance(cobj, dict) else None,
                    )
                )
