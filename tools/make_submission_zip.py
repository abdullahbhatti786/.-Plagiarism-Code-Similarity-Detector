"""Build a clean, self-contained CodeSleuth submission ZIP archive.

Usage:
    python3 tools/make_submission_zip.py [--output codesleuth_submission.zip] [--with-testpack]
"""

from __future__ import annotations

import argparse
import os
import zipfile


EXCLUDED_DIR_NAMES = {"__pycache__", ".pytest_cache", ".venv", "venv", ".git"}
EXCLUDED_FILE_NAMES = {".DS_Store"}


def should_exclude(rel_path: str, with_testpack: bool = False) -> bool:
    """Return True if a project-relative path should be excluded from the submission ZIP.

    Why: Keeps generated run data, caches, virtualenvs, audit reports, and nested
    archives out of the grading submission.
    Time complexity: O(D) where D is the path depth (number of segments).
    """
    norm = rel_path.replace("\\", "/").lstrip("./")
    parts = [p for p in norm.split("/") if p]
    if not parts:
        return True

    top = parts[0]
    if norm == "audit/baseline_python.txt" or norm == "audit/":
        return False
    if top.startswith("audit"):
        return True
    if not with_testpack and top == "testpack":
        return True
    if top == "runs" and norm != "runs/.gitkeep":
        return True

    for seg in parts[:-1]:
        if seg in EXCLUDED_DIR_NAMES:
            return True

    fname = parts[-1]
    if fname in EXCLUDED_DIR_NAMES or fname in EXCLUDED_FILE_NAMES:
        return True
    if fname.endswith(".pyc") or fname.endswith(".zip"):
        return True
    return False


def build_submission_zip(
    project_root: str,
    output_name: str = "codesleuth_submission.zip",
    with_testpack: bool = False,
) -> tuple[str, int, int, int]:
    """Create a clean submission ZIP archive and return (zip_path, included, excluded, size_bytes).

    Why: Gives instructors and students a reproducible, stdlib-only packager that
    omits local runtime state while preserving source, tests, docs, and samples.
    Time complexity: O(F + B) where F is total files walked and B is included bytes.
    """
    root_abs = os.path.abspath(project_root)
    out_path = os.path.join(root_abs, output_name)
    if os.path.exists(out_path):
        os.remove(out_path)

    included = 0
    excluded = 0

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in os.walk(root_abs):
            dirnames.sort()
            filenames.sort()
            rel_dir = os.path.relpath(dirpath, root_abs)
            if rel_dir == ".":
                rel_dir = ""

            kept_dirs: list[str] = []
            for dname in dirnames:
                rel_sub = os.path.join(rel_dir, dname) if rel_dir else dname
                if should_exclude(rel_sub + "/", with_testpack=with_testpack):
                    excluded += 1
                else:
                    kept_dirs.append(dname)
            dirnames[:] = kept_dirs

            for fname in filenames:
                rel_file = os.path.join(rel_dir, fname) if rel_dir else fname
                if should_exclude(rel_file, with_testpack=with_testpack):
                    excluded += 1
                    continue
                full_path = os.path.join(dirpath, fname)
                arc_name = rel_file.replace("\\", "/")
                zf.write(full_path, arcname=arc_name)
                included += 1

    size_bytes = os.path.getsize(out_path)
    return out_path, included, excluded, size_bytes


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for packaging the CodeSleuth submission archive.

    Why: Allows one-command archive creation and reports included/excluded counts.
    Time complexity: O(F + B) delegated to build_submission_zip.
    """
    parser = argparse.ArgumentParser(description="Build clean CodeSleuth submission ZIP.")
    parser.add_argument(
        "--output",
        default="codesleuth_submission.zip",
        help="Output ZIP filename in project root (default: codesleuth_submission.zip).",
    )
    parser.add_argument(
        "--with-testpack",
        action="store_true",
        help="Include testpack/ if present.",
    )
    args = parser.parse_args(argv)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path, included, excluded, size_bytes = build_submission_zip(
        project_root=project_root,
        output_name=args.output,
        with_testpack=args.with_testpack,
    )
    print(
        f"Created {os.path.basename(out_path)} | "
        f"Included files: {included} | Excluded items: {excluded} | "
        f"Size: {size_bytes:,} bytes ({size_bytes / 1024:.1f} KB)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
