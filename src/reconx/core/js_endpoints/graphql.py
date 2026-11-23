"""ReconX Stage 33 — GraphQL Reference and Operation Discovery.

Statically identifies GraphQL endpoints, operation names (query, mutation, subscription),
and document fragments without invoking the API or sending introspection queries.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional, Set, Tuple

from reconx.core.js_endpoints.models import GraphQLOperationType, JsGraphQLReference


class GraphQLReferenceExtractor:
    """Extracts GraphQL endpoint routes, operation names, and operation types."""

    # Matches GraphQL operation definitions (e.g. query GetUsers, mutation UpdateUser, subscription OnNewMessage)
    OPERATION_RE = re.compile(
        r'\b(?P<op_type>query|mutation|subscription)\s+(?P<op_name>[A-Za-z0-9_]+)\b',
        re.IGNORECASE,
    )

    # Common GraphQL endpoint URLs
    GRAPHQL_URL_RE = re.compile(
        r'(?:https?://[^"\'\s]+)?/(?:api/)?(?:v[0-9]+/)?(?:graphql|gql)\b',
        re.IGNORECASE,
    )

    # Tagged template literal or gql`...`
    GQL_TAG_RE = re.compile(
        r'gql`(?P<doc>[\s\S]*?)`',
    )

    @classmethod
    def extract_from_source(
        cls,
        source: str,
        source_script_url: str,
    ) -> List[JsGraphQLReference]:
        """Scan source code for static GraphQL operations and endpoint references."""
        references: List[JsGraphQLReference] = []
        seen_ops: Set[Tuple[str, str]] = set()

        # 1. Inspect tagged template literals (gql`...`)
        for m in cls.GQL_TAG_RE.finditer(source):
            doc = m.group("doc")
            start_pos = m.start()
            line = source.count("\n", 0, start_pos) + 1
            op_matches = cls.OPERATION_RE.findall(doc)
            for op_type_str, op_name in op_matches:
                key = (op_type_str.lower(), op_name)
                if key not in seen_ops:
                    seen_ops.add(key)
                    op_type = getattr(GraphQLOperationType, op_type_str.upper(), GraphQLOperationType.UNKNOWN)
                    snippet = doc.strip()[:200]
                    references.append(
                        JsGraphQLReference(
                            graphql_id=f"gql_{uuid.uuid4().hex[:12]}",
                            endpoint_url=None,
                            operation_type=op_type,
                            operation_name=op_name,
                            raw_document_snippet=snippet,
                            source_script_url=source_script_url,
                            source_line=line,
                            confidence=0.95,
                        )
                    )

        # 2. Inspect standalone operation definitions in strings or code
        for m in cls.OPERATION_RE.finditer(source):
            op_type_str = m.group("op_type")
            op_name = m.group("op_name")
            key = (op_type_str.lower(), op_name)
            if key not in seen_ops:
                seen_ops.add(key)
                start_pos = m.start()
                line = source.count("\n", 0, start_pos) + 1
                op_type = getattr(GraphQLOperationType, op_type_str.upper(), GraphQLOperationType.UNKNOWN)
                snippet = source[start_pos : start_pos + 120].strip()
                references.append(
                    JsGraphQLReference(
                        graphql_id=f"gql_{uuid.uuid4().hex[:12]}",
                        endpoint_url=None,
                        operation_type=op_type,
                        operation_name=op_name,
                        raw_document_snippet=snippet,
                        source_script_url=source_script_url,
                        source_line=line,
                        confidence=0.88,
                    )
                )

        # 3. Check for dedicated GraphQL endpoint URLs
        for m in cls.GRAPHQL_URL_RE.finditer(source):
            url_found = m.group(0)
            key = ("endpoint", url_found)
            if key not in seen_ops:
                seen_ops.add(key)
                start_pos = m.start()
                line = source.count("\n", 0, start_pos) + 1
                references.append(
                    JsGraphQLReference(
                        graphql_id=f"gql_{uuid.uuid4().hex[:12]}",
                        endpoint_url=url_found,
                        operation_type=GraphQLOperationType.UNKNOWN,
                        operation_name=None,
                        raw_document_snippet=url_found,
                        source_script_url=source_script_url,
                        source_line=line,
                        confidence=0.92,
                    )
                )

        return references
