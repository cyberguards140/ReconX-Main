import ast
import importlib.util
from pathlib import Path

import yaml

from reconx.core.plugins.base import ReconXPlugin
from reconx.core.plugins.exceptions import PluginValidationError
from reconx.core.plugins.validator import validate_metadata, validate_plugin_security

PLUGINS_DIR = Path(__file__).parent.parent.parent / "plugins"


class PluginLoader:
    @staticmethod
    def is_safe_module(py_file: Path) -> bool:
        with open(py_file, encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(py_file))

        # Check top-level statements: only declarations allowed
        for node in tree.body:
            if not isinstance(
                node,
                (
                    ast.Import,
                    ast.ImportFrom,
                    ast.ClassDef,
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.Assign,
                    ast.AnnAssign,
                    ast.Expr,
                ),
            ):
                return False
            # Check if Expr is just a docstring
            if isinstance(node, ast.Expr) and not isinstance(node.value, ast.Constant):
                return False

        # Deep AST scan: inspect every node across functions, classes, and methods
        for walk_node in ast.walk(tree):
            if isinstance(walk_node, ast.Call):
                if isinstance(walk_node.func, ast.Name):
                    if walk_node.func.id in ("eval", "exec", "__import__", "compile"):
                        return False
                elif isinstance(walk_node.func, ast.Attribute):
                    val_id = getattr(walk_node.func.value, "id", "")
                    attr = walk_node.func.attr
                    if val_id == "os" and attr in (
                        "system",
                        "popen",
                        "spawnl",
                        "spawnv",
                        "execl",
                        "execv",
                    ):
                        return False
                    if val_id in ("subprocess", "pty"):
                        return False
                    if val_id == "pickle" and attr in ("loads", "load"):
                        return False
            elif isinstance(walk_node, (ast.Import, ast.ImportFrom)):
                module_names = []
                if isinstance(walk_node, ast.Import):
                    module_names = [alias.name.split(".")[0] for alias in walk_node.names]
                elif isinstance(walk_node, ast.ImportFrom) and walk_node.module:
                    module_names = [walk_node.module.split(".")[0]]
                if any(m in ("subprocess", "pty", "pickle") for m in module_names):
                    return False
        return True

    @staticmethod
    def unload_plugin_module(name: str) -> None:
        import sys

        mod_key = f"reconx.plugins.{name}"
        if mod_key in sys.modules:
            del sys.modules[mod_key]

    @staticmethod
    def load_plugin(plugin_dir: Path, trusted_root: Path = PLUGINS_DIR) -> type[ReconXPlugin]:
        # Enforce plugin root
        try:
            plugin_dir = plugin_dir.resolve(strict=True)
            plugin_root = trusted_root.resolve(strict=True)
            if not plugin_dir.is_relative_to(plugin_root):
                raise PluginValidationError(
                    "Path traversal blocked: plugin outside of trusted root."
                )
        except Exception as e:
            raise PluginValidationError(f"Invalid plugin path: {e}") from e

        yaml_file = plugin_dir / "plugin.yaml"
        py_file = plugin_dir / "plugin.py"

        if not yaml_file.exists():
            raise PluginValidationError(f"Missing plugin.yaml in {plugin_dir}")
        if not py_file.exists():
            raise PluginValidationError(f"Missing plugin.py in {plugin_dir}")

        with open(yaml_file, encoding="utf-8") as f:
            metadata = yaml.safe_load(f)

        if not isinstance(metadata, dict):
            raise PluginValidationError("Invalid plugin.yaml format")

        # Manifest validation
        for field in ["name", "version", "author"]:
            if field not in metadata or not metadata[field]:
                raise PluginValidationError(f"Manifest missing required field: {field}")

        validate_metadata(metadata)
        validate_plugin_security(py_file)

        if not PluginLoader.is_safe_module(py_file):
            raise PluginValidationError("Plugin contains execution at module level.")

        # Load the module
        spec = importlib.util.spec_from_file_location(f"reconx.plugins.{metadata['name']}", py_file)
        if spec is None or spec.loader is None:
            raise PluginValidationError(f"Could not load python module from {py_file}")

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # Find register() entrypoint
        if not hasattr(module, "register"):
            raise PluginValidationError(f"Plugin must expose a register() entrypoint in {py_file}")

        plugin_class = module.register()

        if not plugin_class or not issubclass(plugin_class, ReconXPlugin):
            raise PluginValidationError(
                f"register() must return a ReconXPlugin subclass in {py_file}"
            )

        try:
            # Test instantiation to catch missing abstract methods
            _ = plugin_class()
        except TypeError as e:
            raise PluginValidationError(
                f"Plugin class {plugin_class.__name__} cannot be instantiated: {e}"
            ) from e

        return plugin_class
