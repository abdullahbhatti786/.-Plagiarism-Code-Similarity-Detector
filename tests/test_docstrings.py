"""Enforce that every function and method in engine/, app.py, and cli.py has a docstring."""

import ast
from pathlib import Path

import config

BASE = Path(config.BASE_DIR)


def test_every_function_has_docstring():
    targets = sorted(
        [BASE / "config.py", BASE / "app.py", BASE / "cli.py"]
        + list((BASE / "engine").rglob("*.py"))
    )
    missing: list[str] = []
    for path in targets:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        rel = path.relative_to(BASE)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                doc = ast.get_docstring(node)
                if not doc or not doc.strip():
                    missing.append(f"{rel}:{node.lineno} {node.name}")

    assert missing == [], f"Functions missing docstrings: {missing}"
