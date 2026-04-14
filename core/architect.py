"""
N.E.O.N Architect Engine
Autonomous project scanning — AST-based dependency mapping for multi-file refactoring.
LangChain tool compatible.
"""
import os
import ast
import logging
from typing import Any

logger = logging.getLogger("neon.architect")


class ProjectArchitect:
    def __init__(self, root_dir: str | None = None):
        self.root_dir   = root_dir or os.getcwd()
        self.project_map: dict[str, Any] = {}

    def scan_project(self) -> dict:
        """Recursively scan Python files and extract classes/functions/imports."""
        self.project_map = {}
        _skip = {".venv", "__pycache__", ".git", "dist", "build", "node_modules", ".idea"}
        for root, dirs, files in os.walk(self.root_dir):
            dirs[:] = [d for d in dirs if d not in _skip]
            for f in files:
                if f.endswith(".py"):
                    full  = os.path.join(root, f)
                    rel   = os.path.relpath(full, self.root_dir)
                    self.project_map[rel] = self._analyze(full)
        return self.project_map

    def _analyze(self, path: str) -> dict:
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                tree = ast.parse(f.read())
            result: dict[str, list] = {"classes": [], "functions": [], "imports": []}
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    result["classes"].append(node.name)
                elif isinstance(node, ast.FunctionDef):
                    result["functions"].append(node.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        result["imports"].append(alias.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    result["imports"].append(node.module)
            return result
        except Exception as e:
            return {"error": str(e)}

    def find_dependency_chain(self, symbol: str) -> list[str]:
        """Find which files export or import a specific symbol."""
        if not self.project_map:
            self.scan_project()
        found = []
        for f, data in self.project_map.items():
            if symbol in data.get("classes", []) or symbol in data.get("functions", []):
                found.append(f"EXPORTED: {f}")
            elif any(symbol in imp for imp in data.get("imports", [])):
                found.append(f"IMPORTED: {f}")
        return found

    def summarize(self) -> str:
        if not self.project_map:
            self.scan_project()
        total_funcs   = sum(len(v.get("functions", [])) for v in self.project_map.values())
        total_classes = sum(len(v.get("classes", []))   for v in self.project_map.values())
        return (
            f"Project: {self.root_dir}\n"
            f"Files: {len(self.project_map)}\n"
            f"Functions: {total_funcs}\n"
            f"Classes: {total_classes}"
        )


def get_architect_tool():
    """Return a LangChain-compatible tool dict."""
    from langchain_core.tools import tool

    @tool
    def architect_scan(symbol: str = "") -> str:
        """Scan the N.E.O.N. codebase. If 'symbol' provided, find its dependency chain."""
        arch = ProjectArchitect()
        if symbol:
            chain = arch.find_dependency_chain(symbol)
            return "\n".join(chain) if chain else f"'{symbol}' not found in codebase."
        return arch.summarize()

    return architect_scan
