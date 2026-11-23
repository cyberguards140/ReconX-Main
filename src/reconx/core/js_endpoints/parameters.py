"""ReconX Stage 33 — Parameter and Placeholder Intelligence.

Extracts query parameter keys and path placeholders (:id, {id}, ${id}) from statically
visible endpoint references while redacting any sensitive token, secret, or key values.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Set, Tuple
from urllib.parse import parse_qs, urlsplit

from reconx.core.js_endpoints.ast_parser import AstNode, ObjectExpressionNode
from reconx.core.js_endpoints.models import JsParameterReference, ParameterType


class ParameterExtractor:
    """Extracts parameter names, placeholders, and redacted samples from URLs and AST nodes."""

    # Path parameter placeholder patterns (:id, {id}, <id>, ${id})
    PATH_PLACEHOLDER_RE = re.compile(r'/:([a-zA-Z0-9_]+)|/\{([a-zA-Z0-9_]+)\}|/<([a-zA-Z0-9_]+)>|/\$\{([a-zA-Z0-9_]+)\}')

    # Regex detecting sensitive parameter names whose literal values must be redacted
    SENSITIVE_PARAM_NAMES = {
        "token", "access_token", "id_token", "refresh_token", "auth", "authorization",
        "api_key", "apikey", "key", "secret", "password", "passwd", "pwd", "jwt",
        "session", "sessionid", "sess", "csrf", "xsrf", "signature", "sig",
        "private", "credential", "code", "client_secret"
    }

    @classmethod
    def extract_from_endpoint(
        cls,
        endpoint_id: str,
        endpoint_str: str,
        source_script_url: str,
        line: Optional[int] = None,
        params_node: Optional[AstNode] = None,
    ) -> Tuple[List[str], List[str], List[JsParameterReference]]:
        """Extract query params, path placeholders, and parameter reference records."""
        query_param_names: List[str] = []
        path_placeholders: List[str] = []
        records: List[JsParameterReference] = []
        seen_keys: Set[str] = set()

        # 1. Path placeholders in the URL string
        for m in cls.PATH_PLACEHOLDER_RE.finditer(endpoint_str):
            placeholder = m.group(1) or m.group(2) or m.group(3) or m.group(4)
            if placeholder and placeholder not in seen_keys:
                seen_keys.add(placeholder)
                path_placeholders.append(f":{placeholder}")
                records.append(
                    JsParameterReference(
                        param_id=f"param_{uuid.uuid4().hex[:12]}",
                        endpoint_id=endpoint_id,
                        param_name=placeholder,
                        param_type=ParameterType.PATH_PLACEHOLDER,
                        example_literal=None,
                        source_script_url=source_script_url,
                        source_line=line,
                    )
                )

        # 2. Query parameters in URL string
        try:
            parts = urlsplit(endpoint_str)
            if parts.query:
                parsed_query = parse_qs(parts.query, keep_blank_values=True)
                for q_name, q_vals in parsed_query.items():
                    if q_name not in seen_keys:
                        seen_keys.add(q_name)
                        query_param_names.append(q_name)

                        # Redact sensitive values
                        sample_val = q_vals[0] if q_vals and q_vals[0] else None
                        if q_name.lower() in cls.SENSITIVE_PARAM_NAMES and sample_val:
                            sample_val = "[REDACTED_SECRET]"

                        records.append(
                            JsParameterReference(
                                param_id=f"param_{uuid.uuid4().hex[:12]}",
                                endpoint_id=endpoint_id,
                                param_name=q_name,
                                param_type=ParameterType.QUERY,
                                example_literal=sample_val,
                                source_script_url=source_script_url,
                                source_line=line,
                            )
                        )
        except Exception:
            pass

        # 3. Object-based params node (e.g. axios { params: { page: 1, limit: 20 } })
        if params_node and isinstance(params_node, ObjectExpressionNode):
            for k, prop_node in params_node.properties.items():
                if k not in seen_keys:
                    seen_keys.add(k)
                    query_param_names.append(k)
                    records.append(
                        JsParameterReference(
                            param_id=f"param_{uuid.uuid4().hex[:12]}",
                            endpoint_id=endpoint_id,
                            param_name=k,
                            param_type=ParameterType.QUERY,
                            example_literal=None,
                            source_script_url=source_script_url,
                            source_line=line,
                        )
                    )

        return query_param_names, path_placeholders, records
