"""ReconX Stage 33 — HTTP Client and Request Pattern Recognizer.

Statically recognizes client-side network calls (fetch, XHR, Axios, jQuery, Angular HttpClient,
Superagent, Ky, Got, WebSocket, EventSource, Workers) and extracts request metadata.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.js_endpoints.ast_parser import (
    AstNode,
    CallExpressionNode,
    IdentifierNode,
    LiteralNode,
    MemberExpressionNode,
    ObjectExpressionNode,
)
from reconx.core.js_endpoints.models import HttpClientType


class RecognizedRequestCall:
    """Detailed structural representation of an identified HTTP/network request."""

    def __init__(
        self,
        client_type: HttpClientType,
        target_node: AstNode,
        method: Optional[str] = None,
        headers: Optional[List[str]] = None,
        params_node: Optional[AstNode] = None,
        content_type: Optional[str] = None,
        timeout_ms: Optional[int] = None,
        line: int = 1,
        col: int = 1,
    ):
        self.client_type = client_type
        self.target_node = target_node
        self.method = method
        self.headers = headers or []
        self.params_node = params_node
        self.content_type = content_type
        self.timeout_ms = timeout_ms
        self.line = line
        self.col = col


class HttpClientPatternRecognizer:
    """Recognizes ECMAScript HTTP clients and inspects static request parameters."""

    AXIOS_METHODS = {"get": "GET", "post": "POST", "put": "PUT", "delete": "DELETE", "patch": "PATCH", "head": "HEAD", "options": "OPTIONS"}
    JQUERY_METHODS = {"get": "GET", "post": "POST"}
    ANGULAR_METHODS = {"get": "GET", "post": "POST", "put": "PUT", "delete": "DELETE", "patch": "PATCH", "head": "HEAD"}

    @classmethod
    def analyze_call_expression(cls, call: CallExpressionNode) -> Optional[RecognizedRequestCall]:
        """Analyze a CallExpression AST node for client invocation patterns."""
        if not call.arguments and not call.is_new:
            return None

        callee = call.callee
        line = call.line
        col = call.col

        # 1. Direct fetch(url, options?)
        if isinstance(callee, IdentifierNode) and callee.name == "fetch" and not call.is_new:
            target_node = call.arguments[0]
            method = "GET"
            headers: List[str] = []
            content_type = None
            timeout_ms = None

            if len(call.arguments) > 1 and isinstance(call.arguments[1], ObjectExpressionNode):
                opts = call.arguments[1].properties
                if "method" in opts and isinstance(opts["method"], LiteralNode):
                    method = str(opts["method"].value).upper()
                if "headers" in opts and isinstance(opts["headers"], ObjectExpressionNode):
                    headers = list(opts["headers"].properties.keys())
                    for h_name, h_val in opts["headers"].properties.items():
                        if h_name.lower() == "content-type" and isinstance(h_val, LiteralNode):
                            content_type = str(h_val.value)

            return RecognizedRequestCall(
                client_type=HttpClientType.FETCH,
                target_node=target_node,
                method=method,
                headers=headers,
                content_type=content_type,
                timeout_ms=timeout_ms,
                line=line,
                col=col,
            )

        # 2. Axios patterns (axios.get(url, config), axios.post(url, data, config), axios(config_or_url))
        if isinstance(callee, MemberExpressionNode) and isinstance(callee.object, IdentifierNode) and callee.object.name.lower() == "axios":
            fn = callee.property.lower()
            if fn in cls.AXIOS_METHODS:
                target_node = call.arguments[0]
                method = cls.AXIOS_METHODS[fn]
                headers: List[str] = []
                params_node = None
                config_arg = call.arguments[2] if fn in ("post", "put", "patch") and len(call.arguments) > 2 else (call.arguments[1] if len(call.arguments) > 1 else None)

                if config_arg and isinstance(config_arg, ObjectExpressionNode):
                    if "headers" in config_arg.properties and isinstance(config_arg.properties["headers"], ObjectExpressionNode):
                        headers = list(config_arg.properties["headers"].properties.keys())
                    if "params" in config_arg.properties:
                        params_node = config_arg.properties["params"]

                return RecognizedRequestCall(
                    client_type=HttpClientType.AXIOS,
                    target_node=target_node,
                    method=method,
                    headers=headers,
                    params_node=params_node,
                    line=line,
                    col=col,
                )
            elif fn == "create":
                # axios.create({ baseURL: '...' })
                if call.arguments and isinstance(call.arguments[0], ObjectExpressionNode):
                    props = call.arguments[0].properties
                    if "baseURL" in props:
                        return RecognizedRequestCall(
                            client_type=HttpClientType.AXIOS,
                            target_node=props["baseURL"],
                            method="BASE_URL",
                            line=line,
                            col=col,
                        )

        # Direct axios(url_or_config)
        if isinstance(callee, IdentifierNode) and callee.name.lower() == "axios":
            if isinstance(call.arguments[0], ObjectExpressionNode):
                props = call.arguments[0].properties
                if "url" in props:
                    method = str(props["method"].value).upper() if "method" in props and isinstance(props["method"], LiteralNode) else "GET"
                    return RecognizedRequestCall(
                        client_type=HttpClientType.AXIOS,
                        target_node=props["url"],
                        method=method,
                        line=line,
                        col=col,
                    )
            else:
                return RecognizedRequestCall(
                    client_type=HttpClientType.AXIOS,
                    target_node=call.arguments[0],
                    method="GET",
                    line=line,
                    col=col,
                )

        # 3. jQuery AJAX patterns ($.ajax(opts), $.get(url), $.post(url))
        if isinstance(callee, MemberExpressionNode) and isinstance(callee.object, IdentifierNode) and callee.object.name in ("$", "jQuery"):
            fn = callee.property.lower()
            if fn == "ajax" and call.arguments and isinstance(call.arguments[0], ObjectExpressionNode):
                props = call.arguments[0].properties
                if "url" in props:
                    method = str(props.get("type", props.get("method", LiteralNode("GET", ""))).value).upper() if isinstance(props.get("type", props.get("method")), LiteralNode) else "GET"
                    return RecognizedRequestCall(
                        client_type=HttpClientType.JQUERY_AJAX,
                        target_node=props["url"],
                        method=method,
                        line=line,
                        col=col,
                    )
            elif fn in cls.JQUERY_METHODS:
                return RecognizedRequestCall(
                    client_type=HttpClientType.JQUERY_AJAX,
                    target_node=call.arguments[0],
                    method=cls.JQUERY_METHODS[fn],
                    line=line,
                    col=col,
                )

        # 4. Angular HttpClient (this.http.get(url), http.post(url))
        if isinstance(callee, MemberExpressionNode):
            obj_name = getattr(callee.object, "property", getattr(callee.object, "name", "")).lower()
            if obj_name in ("http", "httpclient"):
                fn = callee.property.lower()
                if fn in cls.ANGULAR_METHODS:
                    return RecognizedRequestCall(
                        client_type=HttpClientType.ANGULAR_HTTP,
                        target_node=call.arguments[0],
                        method=cls.ANGULAR_METHODS[fn],
                        line=line,
                        col=col,
                    )

        # 5. Superagent / Ky / Got (superagent.get(url), ky.get(url), got(url))
        if isinstance(callee, MemberExpressionNode) and isinstance(callee.object, IdentifierNode):
            caller_name = callee.object.name.lower()
            fn = callee.property.lower()
            if caller_name == "superagent" and fn in ("get", "post", "put", "delete"):
                return RecognizedRequestCall(
                    client_type=HttpClientType.SUPERAGENT,
                    target_node=call.arguments[0],
                    method=fn.upper(),
                    line=line,
                    col=col,
                )
            elif caller_name == "ky" and fn in ("get", "post", "put", "delete"):
                return RecognizedRequestCall(
                    client_type=HttpClientType.KY,
                    target_node=call.arguments[0],
                    method=fn.upper(),
                    line=line,
                    col=col,
                )
        elif isinstance(callee, IdentifierNode) and callee.name.lower() == "got":
            return RecognizedRequestCall(
                client_type=HttpClientType.GOT,
                target_node=call.arguments[0],
                method="GET",
                line=line,
                col=col,
            )

        # 6. XMLHttpRequest.open(method, url)
        if isinstance(callee, MemberExpressionNode) and callee.property == "open" and len(call.arguments) >= 2:
            method_node = call.arguments[0]
            url_node = call.arguments[1]
            method = str(method_node.value).upper() if isinstance(method_node, LiteralNode) else "GET"
            return RecognizedRequestCall(
                client_type=HttpClientType.XMLHTTPREQUEST,
                target_node=url_node,
                method=method,
                line=line,
                col=col,
            )

        # 7. WebSocket constructor (new WebSocket(url))
        if call.is_new and isinstance(callee, IdentifierNode) and callee.name in ("WebSocket", "ReconnectingWebSocket"):
            return RecognizedRequestCall(
                client_type=HttpClientType.WEBSOCKET_CTOR,
                target_node=call.arguments[0],
                method="CONNECT",
                line=line,
                col=col,
            )

        # 8. EventSource constructor (new EventSource(url))
        if call.is_new and isinstance(callee, IdentifierNode) and callee.name == "EventSource":
            return RecognizedRequestCall(
                client_type=HttpClientType.EVENT_SOURCE_CTOR,
                target_node=call.arguments[0],
                method="GET",
                line=line,
                col=col,
            )

        # 9. Web Worker and Service Worker constructors
        if call.is_new and isinstance(callee, IdentifierNode) and callee.name in ("Worker", "SharedWorker"):
            return RecognizedRequestCall(
                client_type=HttpClientType.WORKER_CTOR,
                target_node=call.arguments[0],
                method="LOAD",
                line=line,
                col=col,
            )

        # navigator.serviceWorker.register(url)
        if isinstance(callee, MemberExpressionNode) and callee.property == "register":
            obj_str = callee.full_name.lower()
            if "serviceworker" in obj_str:
                return RecognizedRequestCall(
                    client_type=HttpClientType.WORKER_CTOR,
                    target_node=call.arguments[0],
                    method="REGISTER",
                    line=line,
                    col=col,
                )

        # 10. Dynamic import (import(url))
        if isinstance(callee, IdentifierNode) and callee.name == "import":
            return RecognizedRequestCall(
                client_type=HttpClientType.DYNAMIC_IMPORT,
                target_node=call.arguments[0],
                method="IMPORT",
                line=line,
                col=col,
            )

        return None
