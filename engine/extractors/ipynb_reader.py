"""Jupyter Notebook (.ipynb) extractor using Python stdlib json only.

Extracts only code cells in order, strips Jupyter magics (% / %%) and shell
commands (!), and joins them into one virtual Python file for normalization and
side-by-side display. Never executes notebook code or outputs.
"""

from __future__ import annotations

import json

from engine.languages import ExtractedContent, FileLoadError


def extract_ipynb(raw_bytes: bytes, filename: str = "") -> ExtractedContent:
    """Parse a .ipynb JSON file and extract code cells as a virtual Python file.

    Why: Allows .ipynb and .py submissions to be compared directly inside the
    'python' group while ignoring cell outputs, metadata, and markdown cells.
    Time complexity: O(N) where N is the byte size of the notebook JSON.
    """
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    try:
        notebook = json.loads(text)
    except json.JSONDecodeError as exc:
        raise FileLoadError(
            f"Invalid Jupyter notebook JSON in '{filename or 'notebook.ipynb'}': {exc.msg}"
        ) from exc

    if not isinstance(notebook, dict) or not isinstance(notebook.get("cells"), list):
        raise FileLoadError(
            f"Invalid Jupyter notebook structure in '{filename or 'notebook.ipynb'}': missing 'cells' list."
        )

    cell_blocks: list[str] = []
    total_cells = len(notebook["cells"])
    code_cells = 0

    for cell in notebook["cells"]:
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        code_cells += 1
        source = cell.get("source", "")
        if isinstance(source, list):
            raw_cell = "".join(str(part) for part in source)
        elif isinstance(source, str):
            raw_cell = source
        else:
            raw_cell = ""

        # Drop IPython magic lines (%) and shell escapes (!) while keeping code lines
        kept_lines = [
            line
            for line in raw_cell.replace("\r\n", "\n").splitlines()
            if not line.lstrip().startswith(("%", "!"))
        ]
        cleaned_cell = "\n".join(kept_lines).strip("\n")
        if cleaned_cell:
            cell_blocks.append(cleaned_cell)

    virtual_python = "\n\n".join(cell_blocks)
    lines = virtual_python.splitlines() if virtual_python else []
    return ExtractedContent(
        display_text=virtual_python,
        lines=lines,
        metadata={
            "is_notebook": True,
            "total_cells": total_cells,
            "code_cells": code_cells,
        },
    )
