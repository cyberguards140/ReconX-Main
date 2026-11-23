"""ReconX Stage 34 — Method Inference and Detection Engine.

Analyzes path heuristics, REST conventions, AST declarations, and HTTP observation
to classify and infer HTTP methods while maintaining strict pure reconnaissance safety boundaries.
"""

from __future__ import annotations

import re
from typing import List, Optional, Set, Tuple

SAFE_VALIDATION_METHODS = {"GET", "HEAD"}
STANDARD_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}


class MethodInferenceEngine:
    """Heuristic engine for HTTP method detection and inference."""

    @staticmethod
    def infer_methods(
        canonical_path: str,
        declared_method: Optional[str] = None,
        observed_method: Optional[str] = None,
        category: Optional[str] = None,
    ) -> Tuple[str, List[str], List[str], List[str]]:
        """Determine primary method, declared methods, observed methods, and inferred methods.

        Returns (primary_method, methods_declared, methods_observed, methods_inferred).
        """
        declared: List[str] = []
        observed: List[str] = []
        inferred: List[str] = []

        if declared_method:
            m = declared_method.upper().strip()
            if m:
                declared.append(m)

        if observed_method:
            m = observed_method.upper().strip()
            if m:
                observed.append(m)

        path_lower = canonical_path.lower()

        # Heuristic inferences based on endpoint patterns
        if category == "graphql" or "graphql" in path_lower:
            inferred.extend(["POST", "GET"])
        elif any(verb in path_lower for verb in ("/delete", "/remove", "/destroy", "/cancel")):
            inferred.extend(["DELETE", "POST"])
        elif any(verb in path_lower for verb in ("/create", "/add", "/insert", "/register", "/upload")):
            inferred.extend(["POST"])
        elif any(verb in path_lower for verb in ("/update", "/edit", "/modify", "/patch", "/save")):
            inferred.extend(["PUT", "PATCH", "POST"])
        elif any(verb in path_lower for verb in ("/search", "/query", "/find", "/list", "/get", "/export", "/download")):
            inferred.extend(["GET"])
        elif "{" in path_lower and "}" in path_lower:
            # RESTful parameterized member resource e.g. /items/{id}
            inferred.extend(["GET", "PUT", "PATCH", "DELETE"])
        else:
            # RESTful collection noun or general route e.g. /items
            inferred.extend(["GET", "POST"])

        # Deduplicate while preserving order
        inferred = [m for i, m in enumerate(inferred) if m not in inferred[:i]]

        # Determine primary method
        if declared:
            primary_method = declared[0]
        elif observed:
            primary_method = observed[0]
        elif inferred:
            # Prioritize GET if in inferred, else first
            primary_method = "GET" if "GET" in inferred else inferred[0]
        else:
            primary_method = "GET"

        return primary_method, declared, observed, inferred

    @staticmethod
    def is_safe_for_validation(method: str) -> bool:
        """Enforce strict read-only boundary: ONLY GET and HEAD are permitted for network validation."""
        return method.upper() in SAFE_VALIDATION_METHODS
