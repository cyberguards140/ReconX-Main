"""ReconX Stage 33 — ECMAScript AST Tokenizer, Parser & Constant Propagation Engine.

Implements pure-Python static parsing of ECMAScript scripts into structured AST nodes,
constant propagation for URL expressions, and recursive traversal within bounded resource budgets.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, Generator, List, Optional, Set, Tuple

from reconx.core.js_endpoints.models import AstNodeType, ResolutionStatus

logger = logging.getLogger("reconx.core.js_endpoints.ast_parser")


class AstNode:
    """Base class for parsed ECMAScript AST nodes."""
    def __init__(self, node_type: AstNodeType, line: int = 1, col: int = 1):
        self.node_type = node_type
        self.line = line
        self.col = col

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} line={self.line}>"


class LiteralNode(AstNode):
    """String, number, or boolean literal."""
    def __init__(self, value: Any, raw: str, line: int = 1, col: int = 1):
        super().__init__(AstNodeType.LITERAL, line, col)
        self.value = value
        self.raw = raw


class TemplateLiteralNode(AstNode):
    """Template literal string with possible expressions (${...})."""
    def __init__(self, quasis: List[str], expressions: List[AstNode], line: int = 1, col: int = 1):
        super().__init__(AstNodeType.TEMPLATE_LITERAL, line, col)
        self.quasis = quasis
        self.expressions = expressions


class BinaryExpressionNode(AstNode):
    """Binary expression (primarily '+' concatenation)."""
    def __init__(self, operator: str, left: AstNode, right: AstNode, line: int = 1, col: int = 1):
        super().__init__(AstNodeType.BINARY_EXPRESSION, line, col)
        self.operator = operator
        self.left = left
        self.right = right


class IdentifierNode(AstNode):
    """Variable or function identifier name."""
    def __init__(self, name: str, line: int = 1, col: int = 1):
        super().__init__(AstNodeType.UNKNOWN, line, col)
        self.name = name


class MemberExpressionNode(AstNode):
    """Object property access (e.g. axios.get, this.http.post)."""
    def __init__(self, obj: AstNode, prop: str, line: int = 1, col: int = 1):
        super().__init__(AstNodeType.MEMBER_EXPRESSION, line, col)
        self.object = obj
        self.property = prop

    @property
    def full_name(self) -> str:
        if isinstance(self.object, MemberExpressionNode):
            return f"{self.object.full_name}.{self.property}"
        elif isinstance(self.object, IdentifierNode):
            return f"{self.object.name}.{self.property}"
        return self.property


class CallExpressionNode(AstNode):
    """Function call or instantiation (fetch(), axios.get(), new WebSocket())."""
    def __init__(self, callee: AstNode, arguments: List[AstNode], is_new: bool = False, line: int = 1, col: int = 1):
        super().__init__(AstNodeType.CALL_EXPRESSION if not is_new else AstNodeType.NEW_EXPRESSION, line, col)
        self.callee = callee
        self.arguments = arguments
        self.is_new = is_new


class ObjectPropertyNode:
    """Key-value pair in an object expression."""
    def __init__(self, key: str, value: AstNode, line: int = 1):
        self.key = key
        self.value = value
        self.line = line


class ObjectExpressionNode(AstNode):
    """Object literal ({ url: '...', method: 'POST' })."""
    def __init__(self, properties: Dict[str, AstNode], line: int = 1, col: int = 1):
        super().__init__(AstNodeType.OBJECT_EXPRESSION, line, col)
        self.properties = properties


class ArrayExpressionNode(AstNode):
    """Array literal ([...])."""
    def __init__(self, elements: List[AstNode], line: int = 1, col: int = 1):
        super().__init__(AstNodeType.UNKNOWN, line, col)
        self.elements = elements


class VariableDeclarationNode(AstNode):
    """Variable declaration (const API = '/api')."""
    def __init__(self, name: str, init: Optional[AstNode], line: int = 1, col: int = 1):
        super().__init__(AstNodeType.VARIABLE_DECLARATION, line, col)
        self.name = name
        self.init = init


class JsTokenizer:
    """Lexical scanner for JavaScript source extracting tokens and tracking lines."""

    TOKEN_RE = re.compile(
        r"""
        (?P<WHITESPACE>[\s\n\r]+)
        |(?P<COMMENT_LINE>//[^\n]*)
        |(?P<COMMENT_BLOCK>/\*[\s\S]*?\*/)
        |(?P<STRING>'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")
        |(?P<TEMPLATE>`(?:\\.|[^`\\])*`)
        |(?P<NUMBER>\b\d+(?:\.\d+)?\b)
        |(?P<IDENT>[a-zA-Z_$][a-zA-Z0-9_$]*)
        |(?P<PUNCT>[{}()\[\];,.:?+\-*/=<>!&|^%~])
        """,
        re.VERBOSE,
    )

    @classmethod
    def tokenize(cls, source: str) -> List[Tuple[str, str, int, int]]:
        """Return list of (token_type, value, line_number, col_number)."""
        tokens: List[Tuple[str, str, int, int]] = []
        line = 1
        line_start = 0

        for match in cls.TOKEN_RE.finditer(source):
            kind = match.lastgroup
            val = match.group()
            pos = match.start()
            col = pos - line_start + 1

            if kind == "WHITESPACE":
                newlines = val.count("\n")
                if newlines:
                    line += newlines
                    line_start = val.rfind("\n") + pos + 1
                continue
            elif kind in ("COMMENT_LINE", "COMMENT_BLOCK"):
                newlines = val.count("\n")
                if newlines:
                    line += newlines
                    line_start = val.rfind("\n") + pos + 1
                continue

            tokens.append((kind, val, line, col))

        return tokens


class JsAstParser:
    """Safe, budget-controlled ECMAScript AST parser and expression evaluator."""

    def __init__(
        self,
        max_depth: int = 50,
        max_nodes: int = 50000,
        enable_constant_propagation: bool = True,
    ):
        self.max_depth = max_depth
        self.max_nodes = max_nodes
        self.enable_constant_propagation = enable_constant_propagation
        self.node_count = 0
        self.constants: Dict[str, str] = {}
        self.variable_nodes: Dict[str, AstNode] = {}
        self.call_expressions: List[CallExpressionNode] = []
        self.all_literals: List[LiteralNode] = []
        self.all_templates: List[TemplateLiteralNode] = []

    def parse_source(self, source: str) -> None:
        """Parse source into AST expressions, collect calls and evaluate constants."""
        if not source:
            return

        tokens = JsTokenizer.tokenize(source)
        self.node_count = 0
        self.constants.clear()
        self.variable_nodes.clear()
        self.call_expressions.clear()
        self.all_literals.clear()
        self.all_templates.clear()

        i = 0
        n = len(tokens)

        while i < n and self.node_count < self.max_nodes:
            kind, val, line, col = tokens[i]

            # 1. Variable Declarations (const / let / var X = ...)
            if kind == "IDENT" and val in ("const", "let", "var"):
                if i + 3 < n and tokens[i + 1][0] == "IDENT" and tokens[i + 2][1] == "=":
                    var_name = tokens[i + 1][1]
                    expr_node, next_i = self._parse_expression(tokens, i + 3)
                    if expr_node:
                        self.variable_nodes[var_name] = expr_node
                        resolved_str = self.evaluate_string_expression(expr_node)
                        if resolved_str and self.enable_constant_propagation:
                            self.constants[var_name] = resolved_str
                    i = next_i
                    continue

            # 2. Member calls or function calls (e.g. fetch(...), axios.get(...))
            if kind == "IDENT" or (kind == "PUNCT" and val == "("):
                # Try parsing as call expression
                call_node, next_i = self._try_parse_call(tokens, i)
                if call_node:
                    self.call_expressions.append(call_node)
                    i = next_i
                    continue

            # 3. New expressions (new WebSocket(...), new EventSource(...))
            if kind == "IDENT" and val == "new" and i + 1 < n:
                call_node, next_i = self._try_parse_call(tokens, i + 1, is_new=True)
                if call_node:
                    self.call_expressions.append(call_node)
                    i = next_i
                    continue

            # 4. Standalone string literals
            if kind == "STRING":
                cleaned = val[1:-1]
                lit = LiteralNode(cleaned, val, line, col)
                self.all_literals.append(lit)
                self.node_count += 1

            # 5. Standalone template literals
            elif kind == "TEMPLATE":
                tmpl = self._parse_template_token(val, line, col)
                self.all_templates.append(tmpl)
                self.node_count += 1

            i += 1

    def _parse_template_token(self, val: str, line: int, col: int) -> TemplateLiteralNode:
        """Parse raw template literal string into quasis and expression placeholders."""
        inner = val[1:-1]
        quasis = []
        expressions: List[AstNode] = []
        # Match ${...}
        parts = re.split(r'\$\{([^}]+)\}', inner)
        for idx, part in enumerate(parts):
            if idx % 2 == 0:
                quasis.append(part)
            else:
                expressions.append(IdentifierNode(part.strip(), line, col))
        return TemplateLiteralNode(quasis=quasis, expressions=expressions, line=line, col=col)

    def _parse_expression(self, tokens: List[Tuple[str, str, int, int]], start_idx: int) -> Tuple[Optional[AstNode], int]:
        """Parse an expression starting at start_idx up to delimiter (; or ,)."""
        if start_idx >= len(tokens):
            return None, start_idx

        kind, val, line, col = tokens[start_idx]
        left_node: Optional[AstNode] = None
        curr_idx = start_idx

        if kind == "STRING":
            left_node = LiteralNode(val[1:-1], val, line, col)
            self.all_literals.append(left_node)
            self.node_count += 1
            curr_idx += 1
        elif kind == "TEMPLATE":
            left_node = self._parse_template_token(val, line, col)
            self.all_templates.append(left_node)
            self.node_count += 1
            curr_idx += 1
        elif kind == "IDENT":
            # Could be identifier or member expression
            left_node = IdentifierNode(val, line, col)
            curr_idx += 1
            while curr_idx + 1 < len(tokens) and tokens[curr_idx][1] == "." and tokens[curr_idx + 1][0] == "IDENT":
                prop = tokens[curr_idx + 1][1]
                left_node = MemberExpressionNode(left_node, prop, line, col)
                curr_idx += 2
        elif kind == "PUNCT" and val == "{":
            obj_node, curr_idx = self._parse_object(tokens, curr_idx)
            return obj_node, curr_idx
        elif kind == "PUNCT" and val == "[":
            arr_node, curr_idx = self._parse_array(tokens, curr_idx)
            return arr_node, curr_idx

        if not left_node:
            return None, curr_idx + 1

        # Check for binary '+' concatenation
        while curr_idx < len(tokens) and tokens[curr_idx][1] == "+":
            op = tokens[curr_idx][1]
            right_node, next_idx = self._parse_expression(tokens, curr_idx + 1)
            if right_node:
                left_node = BinaryExpressionNode(op, left_node, right_node, line, col)
                curr_idx = next_idx
            else:
                break

        return left_node, curr_idx

    def _parse_object(self, tokens: List[Tuple[str, str, int, int]], start_idx: int) -> Tuple[Optional[ObjectExpressionNode], int]:
        """Parse object literal { key: val, ... }."""
        line = tokens[start_idx][2]
        col = tokens[start_idx][3]
        properties: Dict[str, AstNode] = {}
        idx = start_idx + 1
        n = len(tokens)

        while idx < n and tokens[idx][1] != "}":
            t_kind, t_val, _, _ = tokens[idx]
            if t_kind in ("IDENT", "STRING") and idx + 1 < n and tokens[idx + 1][1] == ":":
                key = t_val[1:-1] if t_kind == "STRING" else t_val
                val_node, next_idx = self._parse_expression(tokens, idx + 2)
                if val_node:
                    properties[key] = val_node
                    idx = next_idx
                else:
                    idx += 2
                if idx < n and tokens[idx][1] == ",":
                    idx += 1
                continue
            idx += 1

        end_idx = idx + 1 if idx < n and tokens[idx][1] == "}" else idx
        return ObjectExpressionNode(properties, line, col), end_idx

    def _parse_array(self, tokens: List[Tuple[str, str, int, int]], start_idx: int) -> Tuple[Optional[ArrayExpressionNode], int]:
        """Parse array literal [item1, item2]."""
        line = tokens[start_idx][2]
        col = tokens[start_idx][3]
        elements: List[AstNode] = []
        idx = start_idx + 1
        n = len(tokens)

        while idx < n and tokens[idx][1] != "]":
            elem_node, next_idx = self._parse_expression(tokens, idx)
            if elem_node:
                elements.append(elem_node)
                idx = next_idx
            else:
                idx += 1
            if idx < n and tokens[idx][1] == ",":
                idx += 1

        end_idx = idx + 1 if idx < n and tokens[idx][1] == "]" else idx
        return ArrayExpressionNode(elements, line, col), end_idx

    def _try_parse_call(
        self,
        tokens: List[Tuple[str, str, int, int]],
        start_idx: int,
        is_new: bool = False,
    ) -> Tuple[Optional[CallExpressionNode], int]:
        """Try parsing call expression (callee(...) or new Callee(...))."""
        kind, val, line, col = tokens[start_idx]
        if kind != "IDENT":
            return None, start_idx

        # Callee may be Identifier (fetch) or MemberExpression (axios.get)
        callee: AstNode = IdentifierNode(val, line, col)
        curr = start_idx + 1
        n = len(tokens)

        while curr + 1 < n and tokens[curr][1] == "." and tokens[curr + 1][0] == "IDENT":
            prop = tokens[curr + 1][1]
            callee = MemberExpressionNode(callee, prop, line, col)
            curr += 2

        if curr < n and tokens[curr][1] == "(":
            # Parse arguments
            args: List[AstNode] = []
            arg_idx = curr + 1
            while arg_idx < n and tokens[arg_idx][1] != ")":
                arg_node, next_idx = self._parse_expression(tokens, arg_idx)
                if arg_node:
                    args.append(arg_node)
                    arg_idx = next_idx
                else:
                    arg_idx += 1
                if arg_idx < n and tokens[arg_idx][1] == ",":
                    arg_idx += 1

            end_idx = arg_idx + 1 if arg_idx < n and tokens[arg_idx][1] == ")" else arg_idx
            call_node = CallExpressionNode(callee, args, is_new=is_new, line=line, col=col)
            self.node_count += 1
            return call_node, end_idx

        return None, start_idx

    def evaluate_string_expression(self, node: AstNode) -> Optional[str]:
        """Evaluate an AST expression into a resolved string using constant table."""
        if isinstance(node, LiteralNode):
            return str(node.value)
        elif isinstance(node, IdentifierNode):
            return self.constants.get(node.name)
        elif isinstance(node, BinaryExpressionNode) and node.operator == "+":
            left_str = self.evaluate_string_expression(node.left)
            right_str = self.evaluate_string_expression(node.right)
            if left_str is not None and right_str is not None:
                return left_str + right_str
        elif isinstance(node, TemplateLiteralNode):
            # Check if all expressions can be resolved
            built_parts = []
            for i, q in enumerate(node.quasis):
                built_parts.append(q)
                if i < len(node.expressions):
                    expr_val = self.evaluate_string_expression(node.expressions[i])
                    if expr_val is not None:
                        built_parts.append(expr_val)
                    else:
                        return None  # Unresolved dynamic part
            return "".join(built_parts)
        return None

    def evaluate_expression_fidelity(self, node: AstNode, depth: int = 0) -> Tuple[str, ResolutionStatus, List[str]]:
        """Evaluate node into string representation, resolution status, and unresolved variable names."""
        if depth > self.max_depth:
            return "", ResolutionStatus.UNRESOLVED, []

        unresolved_vars: List[str] = []

        if isinstance(node, LiteralNode):
            return str(node.value), ResolutionStatus.RESOLVED, []

        elif isinstance(node, IdentifierNode):
            if node.name in self.constants:
                return self.constants[node.name], ResolutionStatus.RESOLVED, []
            elif node.name in self.variable_nodes and depth < 10:
                return self.evaluate_expression_fidelity(self.variable_nodes[node.name], depth=depth + 1)
            return f"${{{node.name}}}", ResolutionStatus.UNRESOLVED, [node.name]

        elif isinstance(node, BinaryExpressionNode) and node.operator == "+":
            left_s, left_status, left_vars = self.evaluate_expression_fidelity(node.left, depth=depth + 1)
            right_s, right_status, right_vars = self.evaluate_expression_fidelity(node.right, depth=depth + 1)
            all_vars = left_vars + right_vars
            if left_status == ResolutionStatus.RESOLVED and right_status == ResolutionStatus.RESOLVED:
                return left_s + right_s, ResolutionStatus.RESOLVED, []
            elif left_status == ResolutionStatus.RESOLVED or right_status == ResolutionStatus.RESOLVED:
                return left_s + right_s, ResolutionStatus.PARTIALLY_RESOLVED, all_vars
            return left_s + right_s, ResolutionStatus.UNRESOLVED, all_vars

        elif isinstance(node, TemplateLiteralNode):
            parts = []
            has_unresolved = False
            has_resolved_expr = False
            for i, q in enumerate(node.quasis):
                parts.append(q)
                if i < len(node.expressions):
                    expr_node = node.expressions[i]
                    expr_s, expr_st, expr_v = self.evaluate_expression_fidelity(expr_node, depth=depth + 1)
                    parts.append(expr_s)
                    if expr_st == ResolutionStatus.RESOLVED:
                        has_resolved_expr = True
                    else:
                        has_unresolved = True
                        unresolved_vars.extend(expr_v)
            rendered = "".join(parts)
            if not node.expressions:
                return rendered, ResolutionStatus.RESOLVED, []
            elif not has_unresolved:
                return rendered, ResolutionStatus.RESOLVED, []
            elif any(q for q in node.quasis) or has_resolved_expr:
                return rendered, ResolutionStatus.PARTIALLY_RESOLVED, unresolved_vars
            return rendered, ResolutionStatus.UNRESOLVED, unresolved_vars

        elif isinstance(node, MemberExpressionNode):
            full_name = node.full_name
            return f"${{{full_name}}}", ResolutionStatus.UNRESOLVED, [full_name]

        elif isinstance(node, CallExpressionNode):
            callee_name = node.callee.full_name if isinstance(node.callee, MemberExpressionNode) else getattr(node.callee, "name", "call")
            return f"${{{callee_name}()}}", ResolutionStatus.UNRESOLVED, [callee_name]

        return "", ResolutionStatus.UNRESOLVED, []
