"""
ReconX Stage 35 — Structural Validator & Explicit Warning / Error Catalogue.

Validates normalized OpenAPI 3.0/3.1/3.2, Swagger 2.0, and JSON Schema documents,
ensuring malformed, partially parsed, and unsupported documents are explicitly
reported rather than silently dropped.
"""

from __future__ import annotations

import re
from typing import Dict, List, Set

from reconx.core.api_schema.models import (
    NormalizedSpecDocument,
    RefResolutionStatus,
    SpecFormatFamily,
    SpecValidationIssue,
    SpecValidationStatus,
    ValidationSeverity,
)


VALID_HTTP_METHODS_OAS3 = {"GET", "PUT", "POST", "DELETE", "OPTIONS", "HEAD", "PATCH", "TRACE"}
VALID_HTTP_METHODS_OAS32 = VALID_HTTP_METHODS_OAS3 | {"QUERY"}
VALID_HTTP_METHODS_SWAGGER2 = {"GET", "PUT", "POST", "DELETE", "OPTIONS", "HEAD", "PATCH"}
VALID_PARAM_LOCATIONS_OAS3 = {"query", "header", "path", "cookie"}
VALID_PARAM_LOCATIONS_SWAGGER2 = {"query", "header", "path", "formData", "body"}
_PATH_PARAM_RE = re.compile(r"\{([^{}]+)\}")


class SpecValidator:
    """Structural validator producing explainable issues and explicit validation state."""

    def validate(
        self,
        spec: NormalizedSpecDocument,
        raw_doc: Dict | None = None,
    ) -> NormalizedSpecDocument:
        issues: List[SpecValidationIssue] = list(spec.validation_issues)

        if not spec.is_supported:
            if spec.validation_status not in (
                SpecValidationStatus.UNSUPPORTED_FORMAT,
                SpecValidationStatus.UNSUPPORTED_VERSION,
            ):
                spec.validation_status = SpecValidationStatus.UNSUPPORTED_FORMAT
            spec.validation_issues = issues
            return spec

        if raw_doc is not None and not isinstance(raw_doc, dict):
            issues.append(
                SpecValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="ROOT_NOT_OBJECT",
                    message="Specification root must be a JSON/YAML mapping/object.",
                    pointer="#",
                )
            )
            spec.validation_issues = issues
            spec.validation_status = SpecValidationStatus.INVALID
            return spec

        if spec.format_family in (SpecFormatFamily.OPENAPI, SpecFormatFamily.SWAGGER):
            self._validate_openapi_swagger(spec, raw_doc or {}, issues)
        elif spec.format_family == SpecFormatFamily.JSON_SCHEMA:
            self._validate_json_schema(spec, raw_doc or {}, issues)

        # Evaluate reference issues
        for ref in spec.references:
            if ref.resolution_status == RefResolutionStatus.UNRESOLVED_MISSING:
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="UNRESOLVED_INTERNAL_REF",
                        message=f"Unresolved internal $ref '{ref.raw_ref}' at {ref.source_pointer}",
                        pointer=ref.source_pointer,
                        section="references",
                    )
                )
            elif ref.resolution_status == RefResolutionStatus.CIRCULAR:
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="CIRCULAR_REF",
                        message=ref.detail or f"Circular reference '{ref.raw_ref}'",
                        pointer=ref.source_pointer,
                        section="references",
                    )
                )
            elif ref.resolution_status in (
                RefResolutionStatus.DEPTH_EXCEEDED,
                RefResolutionStatus.NODE_LIMIT_EXCEEDED,
            ):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="REF_BOUND_EXCEEDED",
                        message=ref.detail or f"Reference expansion limit hit for '{ref.raw_ref}'",
                        pointer=ref.source_pointer,
                        section="references",
                    )
                )
            elif ref.resolution_status == RefResolutionStatus.UNRESOLVED_EXTERNAL_BLOCKED:
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.INFO,
                        code="EXTERNAL_REF_UNRESOLVED",
                        message=f"External $ref '{ref.raw_ref}' recorded without remote/file auto-fetch.",
                        pointer=ref.source_pointer,
                        section="references",
                    )
                )

        spec.validation_issues = issues
        err_count = sum(1 for i in issues if i.severity == ValidationSeverity.ERROR)
        warn_count = sum(1 for i in issues if i.severity == ValidationSeverity.WARNING)

        if err_count > 0:
            if len(spec.operations) > 0 or len(spec.components) > 0 or spec.title:
                spec.is_partial = True
                spec.validation_status = SpecValidationStatus.PARTIALLY_PARSED
            else:
                spec.validation_status = SpecValidationStatus.INVALID
        elif spec.is_partial:
            spec.validation_status = SpecValidationStatus.PARTIALLY_PARSED
        elif warn_count > 0:
            spec.validation_status = SpecValidationStatus.VALID_WITH_WARNINGS
        else:
            spec.validation_status = SpecValidationStatus.VALID

        return spec

    def _validate_openapi_swagger(
        self,
        spec: NormalizedSpecDocument,
        raw_doc: Dict,
        issues: List[SpecValidationIssue],
    ) -> None:
        info = raw_doc.get("info")
        if not isinstance(info, dict):
            issues.append(
                SpecValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="MISSING_INFO_OBJECT",
                    message="Required top-level 'info' object is missing or invalid.",
                    pointer="#/info",
                    section="info",
                )
            )
        else:
            if not info.get("title"):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="MISSING_INFO_TITLE",
                        message="'info.title' is recommended/required by specification.",
                        pointer="#/info/title",
                        section="info",
                    )
                )
            if not info.get("version"):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="MISSING_INFO_VERSION",
                        message="'info.version' is missing.",
                        pointer="#/info/version",
                        section="info",
                    )
                )

        if spec.format_family == SpecFormatFamily.SWAGGER:
            if "paths" not in raw_doc or not isinstance(raw_doc.get("paths"), dict):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="MISSING_PATHS_OBJECT",
                        message="Swagger 2.0 requires top-level 'paths' mapping.",
                        pointer="#/paths",
                        section="paths",
                    )
                )
        else:
            # OpenAPI 3.1+ allows paths/webhooks/components any one present; 3.0 requires paths
            if spec.declared_version and spec.declared_version.startswith("3.0"):
                if "paths" not in raw_doc or not isinstance(raw_doc.get("paths"), dict):
                    issues.append(
                        SpecValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            code="MISSING_PATHS_OBJECT",
                            message="OpenAPI 3.0 requires a top-level 'paths' object.",
                            pointer="#/paths",
                            section="paths",
                        )
                    )
            elif not any(k in raw_doc for k in ("paths", "webhooks", "components")):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="EMPTY_OPENAPI_ROOT",
                        message="OpenAPI specification must define at least one of 'paths', 'webhooks', or 'components'.",
                        pointer="#",
                    )
                )

        # Check server warnings
        if spec.format_family == SpecFormatFamily.OPENAPI and not spec.servers:
            issues.append(
                SpecValidationIssue(
                    severity=ValidationSeverity.INFO,
                    code="DEFAULT_RELATIVE_SERVER",
                    message="No top-level 'servers' defined; OpenAPI defaults to '/' relative to spec origin.",
                    pointer="#/servers",
                    section="servers",
                )
            )

        # Operation validation: duplicate operationIds, paths, parameters, security references
        seen_op_ids: Dict[str, str] = {}
        defined_schemes: Set[str] = {s.scheme_name for s in spec.security_schemes}
        valid_methods = (
            VALID_HTTP_METHODS_SWAGGER2
            if spec.format_family == SpecFormatFamily.SWAGGER
            else (
                VALID_HTTP_METHODS_OAS32
                if (spec.declared_version or "").startswith("3.2")
                else VALID_HTTP_METHODS_OAS3
            )
        )

        for op in spec.operations:
            if not op.path.startswith("/"):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        code="INVALID_PATH_LEADING_SLASH",
                        message=f"Path '{op.path}' must start with '/'.",
                        pointer=f"#/paths/{op.path}",
                        section="paths",
                    )
                )
            if op.http_method.upper() not in valid_methods:
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="UNUSUAL_HTTP_METHOD",
                        message=f"HTTP method '{op.http_method}' on '{op.path}' is outside standard methods for {spec.detected_format.value}.",
                        pointer=f"#/paths/{op.path}/{op.http_method.lower()}",
                        section="paths",
                    )
                )
            if op.operation_id:
                if op.operation_id in seen_op_ids:
                    issues.append(
                        SpecValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            code="DUPLICATE_OPERATION_ID",
                            message=(
                                f"Duplicate operationId '{op.operation_id}' on {op.http_method} {op.path} "
                                f"(first seen at {seen_op_ids[op.operation_id]})."
                            ),
                            pointer=f"#/paths/{op.path}/{op.http_method.lower()}/operationId",
                            section="paths",
                        )
                    )
                else:
                    seen_op_ids[op.operation_id] = f"{op.http_method} {op.path}"

            # Verify path placeholders have parameter definitions
            template_params = set(_PATH_PARAM_RE.findall(op.path))
            declared_path_params = {p.name for p in op.parameters if p.location == "path"}
            missing_path_decls = template_params - declared_path_params
            for pname in sorted(missing_path_decls):
                issues.append(
                    SpecValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="UNDECLARED_PATH_PARAMETER",
                        message=f"Path parameter '{{{pname}}}' in '{op.path}' ({op.http_method}) has no parameter definition.",
                        pointer=f"#/paths/{op.path}/{op.http_method.lower()}/parameters",
                        section="parameters",
                    )
                )

            for p in op.parameters:
                if p.location == "path" and not p.required:
                    issues.append(
                        SpecValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            code="PATH_PARAM_NOT_REQUIRED",
                            message=f"Path parameter '{p.name}' on {op.http_method} {op.path} should declare required=true.",
                            pointer=f"#/paths/{op.path}/{op.http_method.lower()}/parameters",
                            section="parameters",
                        )
                    )

            for req in op.security_requirements:
                if req.scheme_name not in defined_schemes:
                    issues.append(
                        SpecValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            code="UNDEFINED_SECURITY_SCHEME",
                            message=f"Operation {op.http_method} {op.path} references undefined security scheme '{req.scheme_name}'.",
                            pointer=f"#/paths/{op.path}/{op.http_method.lower()}/security",
                            section="security",
                        )
                    )

        if raw_doc.get("x-reconx-unparsed"):
            issues.append(
                SpecValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code="UNPARSED_EXTENSIONS_PRESENT",
                    message="Some specification sections could not be mapped cleanly and are preserved in unparsed metadata.",
                    section="parser",
                )
            )

    def _validate_json_schema(
        self,
        spec: NormalizedSpecDocument,
        raw_doc: Dict,
        issues: List[SpecValidationIssue],
    ) -> None:
        if not any(k in raw_doc for k in ("$schema", "type", "properties", "$defs", "definitions", "allOf", "anyOf", "oneOf")):
            issues.append(
                SpecValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code="MINIMAL_JSON_SCHEMA",
                    message="Standalone JSON Schema contains minimal structural keywords.",
                    pointer="#",
                    section="json_schema",
                )
            )
