import ast
from pathlib import Path

from reconx.core.plugins.exceptions import PluginValidationError


class SecurityScanner(ast.NodeVisitor):
    def __init__(self):
        self.unsafe_calls: list[str] = []
        self.flagged_calls: list[str] = []

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            if node.func.id in ["eval", "exec", "__import__", "compile"]:
                self.unsafe_calls.append(node.func.id)
        elif isinstance(node.func, ast.Attribute):
            val_id = getattr(node.func.value, "id", "")
            attr = node.func.attr
            if val_id == "os" and attr in ["system", "popen", "spawnl", "spawnv", "execl", "execv"]:
                self.unsafe_calls.append(f"os.{attr}")
            elif val_id == "pickle" and attr in ["loads", "load"]:
                self.unsafe_calls.append(f"pickle.{attr}")
            elif val_id == "pty" and attr == "spawn":
                self.unsafe_calls.append(f"pty.{attr}")
            elif val_id == "subprocess":
                self.unsafe_calls.append(f"subprocess.{attr}")
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            base = alias.name.split(".")[0]
            if base in ["subprocess", "pty", "pickle"]:
                self.unsafe_calls.append(f"import {base}")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            base = node.module.split(".")[0]
            if base in ["subprocess", "pty", "pickle"]:
                self.unsafe_calls.append(f"from {base}")
        self.generic_visit(node)


def validate_plugin_security(file_path: Path):
    with open(file_path, encoding="utf-8-sig") as f:
        code = f.read()

    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise PluginValidationError(f"Syntax error in {file_path}: {e}") from e

    scanner = SecurityScanner()
    scanner.visit(tree)

    if scanner.unsafe_calls:
        raise PluginValidationError(f"Unsafe code detected in {file_path}: {scanner.unsafe_calls}")

    if scanner.flagged_calls:
        # In a real app we might log this, for now we let it pass but it's flagged by our scanner
        pass


def validate_metadata(metadata: dict):
    required = ["name", "version", "author"]
    for req in required:
        if req not in metadata:
            raise PluginValidationError(f"Missing required metadata field: {req}")
