"""Safe file and ZIP archive loader for CodeSleuth.

Reads student programming submissions as plain text without ever executing them.
Supports multiple files, folders, ZIP archives, and an optional starter/template
file while enforcing extension filters, zip-slip protection, and size limits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import io
import os
import posixpath
import re
import zipfile
from typing import Iterable, Optional

import config
from engine.languages import (
    ExtractedContent,
    FileLoadError,
    decode_plain_text,
    get_language_spec,
    get_supported_extensions,
    unsupported_reason,
)


@dataclass
class Submission:
    """Represents a single loaded student (or template) submission.

    Why: Keeps extracted display text and lines untouched alongside student ID,
    language group, and format metadata.
    Time complexity: O(L) to split lines where L is the file character length.
    """

    id: str
    filename: str
    raw_text: str
    lines: list[str]
    language: str = "python"
    kind: str = "code"
    extension: str = ".py"
    metadata: dict = field(default_factory=dict)


def decode_bytes(raw_bytes: bytes) -> str:
    """Decode raw file bytes as UTF-8, falling back to Latin-1.

    Why: Student submissions may be saved on Windows/macOS with differing encodings.
    Time complexity: O(N) where N is the byte length of the file.
    """
    try:
        # utf-8-sig automatically strips an optional UTF-8 BOM if present
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw_bytes.decode("latin-1")


def sanitize_filename(filename: str) -> str:
    """Return a safe base filename stripped of directory components and unsafe chars.

    Why: Prevents path-traversal attacks from user-supplied upload filenames.
    Time complexity: O(N) where N is the filename length.
    """
    # Normalize both Windows and POSIX separators before taking the basename
    normalized = filename.replace("\\", "/").strip()
    base = posixpath.basename(normalized)
    # Replace anything outside letters, digits, dot, underscore, hyphen
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    # Strip leading dots so hidden filenames cannot slip through
    cleaned = cleaned.lstrip(".")
    return cleaned or "submission.py"


def is_safe_zip_member(member_name: str) -> bool:
    """Check that a ZIP entry path cannot escape the destination directory (zip-slip).

    Why: Malicious ZIP archives can include '../' or absolute paths like '/etc/passwd'.
    Time complexity: O(K) where K is the number of path characters.
    """
    if not member_name or "\x00" in member_name:
        return False

    normalized = member_name.replace("\\", "/")
    # Reject absolute paths or Windows drive letters (e.g. C:/...)
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        return False

    # Reject any '..' traversal segment
    parts = [p for p in normalized.split("/") if p not in ("", ".")]
    if any(part == ".." for part in parts):
        return False
    return True


def is_ignored_path(path: str, allowed_extensions: Optional[list[str]] = None) -> bool:
    """Return True if a path should be skipped (metadata, hidden file, wrong extension).

    Why: Ignores OS artifacts like __MACOSX, __pycache__, hidden files, and unsupported files.
    Time complexity: O(P) where P is the path length.
    """
    exts = tuple(
        ext.lower() for ext in (allowed_extensions or get_supported_extensions())
    )
    normalized = path.replace("\\", "/")
    parts = [p for p in normalized.split("/") if p and p != "."]
    if not parts:
        return True

    for part in parts:
        # Skip hidden files/folders (e.g. .DS_Store, .git) and __MACOSX / __pycache__
        if part.startswith(".") or part.lower() in config.IGNORED_DIR_NAMES:
            return True

    filename = parts[-1]
    if filename.lower() in config.IGNORED_FILENAMES:
        return True
    _, ext = os.path.splitext(filename)
    return ext.lower() not in exts


def _skip_warning_for_path(
    path: str,
    allowed_extensions: Optional[list[str]] = None,
) -> Optional[str]:
    """Return a user-facing skip reason for unsupported extensions, or None for OS junk.

    Why: Instructors should see clear warnings for unsupported uploads like .pdf,
    while OS artifacts like __MACOSX or .DS_Store remain silent.
    Time complexity: O(P) where P is the path length.
    """
    normalized = path.replace("\\", "/")
    parts = [p for p in normalized.split("/") if p and p != "."]
    if not parts:
        return None
    for part in parts:
        if part.startswith(".") or part.lower() in config.IGNORED_DIR_NAMES:
            return None
    filename = parts[-1]
    if filename.lower() in config.IGNORED_FILENAMES:
        return None
    exts = tuple(
        ext.lower() for ext in (allowed_extensions or get_supported_extensions())
    )
    _, ext = os.path.splitext(filename)
    if ext.lower() not in exts:
        return f"Skipped '{filename}': {unsupported_reason(filename)}"
    return None


def make_unique_id(filename: str, used_ids: set[str]) -> str:
    """Derive a unique student ID from a filename without its extension.

    Why: Avoids collisions when two uploaded folders contain files with the same name.
    Time complexity: O(1) amortized (or O(D) for D duplicate names).
    """
    stem, _ = os.path.splitext(sanitize_filename(filename))
    stem = stem or "student"
    candidate = stem
    suffix = 2
    while candidate in used_ids:
        candidate = f"{stem}_{suffix}"
        suffix += 1
    used_ids.add(candidate)
    return candidate


def _build_submission(filename: str, raw_bytes: bytes, used_ids: set[str]) -> Submission:
    """Validate byte size, extract display text, and construct a Submission object.

    Why: Centralizes size checking and format extraction across folder, ZIP, and HTTP uploads.
    Time complexity: O(N) where N is the file size in bytes.
    """
    if len(raw_bytes) > config.MAX_FILE_SIZE_BYTES:
        raise FileLoadError(
            f"File '{filename}' exceeds the {config.MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB limit."
        )
    safe_name = sanitize_filename(filename)
    _, ext = os.path.splitext(safe_name)
    ext_lower = ext.lower() or ".py"
    spec = get_language_spec(safe_name)

    if spec is not None:
        extracted: ExtractedContent = spec.extractor(raw_bytes, safe_name)
        language = spec.language
        kind = spec.kind
    else:
        extracted = decode_plain_text(raw_bytes, safe_name)
        language = "python"
        kind = "code"

    student_id = make_unique_id(safe_name, used_ids)
    return Submission(
        id=student_id,
        filename=safe_name,
        raw_text=extracted.display_text,
        lines=extracted.lines,
        language=language,
        kind=kind,
        extension=ext_lower,
        metadata=extracted.metadata,
    )


def load_from_zip_bytes(
    zip_bytes: bytes,
    allowed_extensions: Optional[list[str]] = None,
    used_ids: Optional[set[str]] = None,
) -> tuple[list[Submission], list[str]]:
    """Extract allowed source files from an in-memory ZIP archive safely.

    Why: Allows instructors to upload one ZIP of student submissions without writing
    extracted files to disk or risking zip-slip / zip-bomb attacks.
    Time complexity: O(B) where B is total uncompressed bytes read.
    """
    if used_ids is None:
        used_ids = set()
    submissions: list[Submission] = []
    warnings: list[str] = []
    total_uncompressed = 0

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if not is_safe_zip_member(info.filename):
                    warnings.append(f"Blocked unsafe ZIP path: {info.filename}")
                    continue
                if is_ignored_path(info.filename, allowed_extensions):
                    skip_msg = _skip_warning_for_path(info.filename, allowed_extensions)
                    if skip_msg:
                        warnings.append(skip_msg)
                    continue
                if len(submissions) >= config.MAX_UPLOAD_FILES:
                    raise FileLoadError(
                        f"Upload exceeds maximum of {config.MAX_UPLOAD_FILES} files."
                    )
                if info.file_size > config.MAX_FILE_SIZE_BYTES:
                    raise FileLoadError(
                        f"ZIP entry '{info.filename}' exceeds the 5 MB per-file limit."
                    )
                total_uncompressed += info.file_size
                if total_uncompressed > config.MAX_TOTAL_UPLOAD_BYTES:
                    raise FileLoadError("ZIP archive exceeds maximum allowed uncompressed size.")

                raw_bytes = zf.read(info.filename)
                # Double-check actual read size in case ZIP header lied about file_size
                if len(raw_bytes) > config.MAX_FILE_SIZE_BYTES:
                    raise FileLoadError(
                        f"ZIP entry '{info.filename}' exceeds the 5 MB per-file limit."
                    )
                try:
                    sub = _build_submission(info.filename, raw_bytes, used_ids)
                    submissions.append(sub)
                except FileLoadError as exc:
                    warnings.append(f"Skipped '{os.path.basename(info.filename)}': {exc}")
    except zipfile.BadZipFile as exc:
        raise FileLoadError("Uploaded ZIP file is corrupted or invalid.") from exc

    return submissions, warnings


# Filename stems auto-detected as starter templates when none is supplied
AUTO_TEMPLATE_STEMS = ("template", "starter")


def _auto_detect_template(
    submissions: list[Submission],
    template_sub: Optional[Submission],
    warnings: list[str],
) -> tuple[list[Submission], Optional[Submission]]:
    """Auto-detect template.* or starter.* across supported types when none is supplied.

    Why: Instructors often upload a whole folder containing template.py,
    template.cpp, or starter.txt; excluding it avoids false starter matches.
    Time complexity: O(N) where N is the number of loaded submissions.
    """
    if template_sub is not None:
        t_base = os.path.basename(template_sub.filename).lower()
        filtered: list[Submission] = []
        for sub in submissions:
            if (
                os.path.basename(sub.filename).lower() == t_base
                and sub.raw_text == template_sub.raw_text
            ):
                warnings.append(
                    f"Template ignored in student list: '{sub.filename}' matches the uploaded starter template and was excluded from student submissions."
                )
            else:
                filtered.append(sub)
        return filtered, template_sub

    for target_stem in AUTO_TEMPLATE_STEMS:
        for idx, sub in enumerate(submissions):
            stem, _ = os.path.splitext(sub.filename)
            if stem.lower() == target_stem:
                detected = submissions.pop(idx)
                warnings.append(
                    f"Auto-detected '{detected.filename}' as the starter template and excluded it from student submissions."
                )
                return submissions, detected

    return submissions, None


def load_from_folder(
    folder_path: str,
    allowed_extensions: Optional[list[str]] = None,
    template_path: Optional[str] = None,
) -> tuple[list[Submission], Optional[Submission], list[str]]:
    """Recursively load student submissions (and optional template) from a folder.

    Why: Used by the CLI and integration tests to scan a directory on disk.
    Time complexity: O(T) where T is total bytes across all matching files.
    """
    if not os.path.isdir(folder_path):
        raise FileLoadError(f"Folder does not exist: {folder_path}")

    template_abs = os.path.abspath(template_path) if template_path else None
    used_ids: set[str] = set()
    submissions: list[Submission] = []
    warnings: list[str] = []

    collected_paths: list[str] = []
    for root, dirs, files in os.walk(folder_path):
        # Prune ignored directories (and dedicated nested mass_copy test folders)
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".")
            and d.lower() not in config.IGNORED_DIR_NAMES
            and d.lower() != "mass_copy"
        )
        for fname in sorted(files):
            full_path = os.path.join(root, fname)
            if template_abs and os.path.abspath(full_path) == template_abs:
                # Never treat the starter template as a student submission
                continue
            rel_path = os.path.relpath(full_path, folder_path)
            if is_ignored_path(rel_path, allowed_extensions):
                skip_msg = _skip_warning_for_path(rel_path, allowed_extensions)
                if skip_msg:
                    warnings.append(skip_msg)
                continue
            collected_paths.append(full_path)

    if len(collected_paths) > config.MAX_UPLOAD_FILES:
        raise FileLoadError(f"Folder exceeds maximum of {config.MAX_UPLOAD_FILES} files.")

    for full_path in collected_paths:
        file_size = os.path.getsize(full_path)
        if file_size > config.MAX_FILE_SIZE_BYTES:
            raise FileLoadError(f"File '{full_path}' exceeds the 5 MB limit.")
        with open(full_path, "rb") as f:
            raw_bytes = f.read()
        try:
            submissions.append(_build_submission(os.path.basename(full_path), raw_bytes, used_ids))
        except FileLoadError as exc:
            warnings.append(f"Skipped '{os.path.basename(full_path)}': {exc}")

    template_sub = None
    if template_path:
        template_sub = load_single_file(template_path, allowed_extensions)

    submissions, template_sub = _auto_detect_template(submissions, template_sub, warnings)
    return submissions, template_sub, warnings


def load_single_file(
    file_path: str,
    allowed_extensions: Optional[list[str]] = None,
) -> Submission:
    """Load a single file from disk (such as an instructor's starter template).

    Why: Separates template loading from the student submission list.
    Time complexity: O(N) where N is the file byte length.
    """
    if not os.path.isfile(file_path):
        raise FileLoadError(f"File does not exist: {file_path}")
    if is_ignored_path(os.path.basename(file_path), allowed_extensions):
        raise FileLoadError(f"Unsupported file extension for '{file_path}'.")
    if os.path.getsize(file_path) > config.MAX_FILE_SIZE_BYTES:
        raise FileLoadError(f"File '{file_path}' exceeds the 5 MB limit.")
    with open(file_path, "rb") as f:
        raw_bytes = f.read()
    return _build_submission(os.path.basename(file_path), raw_bytes, set())


def load_from_path(
    target_path: str,
    template_path: Optional[str] = None,
    allowed_extensions: Optional[list[str]] = None,
) -> tuple[list[Submission], Optional[Submission], list[str]]:
    """Load submissions from either a folder path or a ZIP file path.

    Why: Gives the CLI a single entry point regardless of whether the user passes
    a directory or a .zip archive.
    Time complexity: O(T) where T is total input bytes.
    """
    if os.path.isdir(target_path):
        return load_from_folder(target_path, allowed_extensions, template_path)
    if os.path.isfile(target_path) and target_path.lower().endswith(".zip"):
        with open(target_path, "rb") as f:
            zip_bytes = f.read()
        submissions, warnings = load_from_zip_bytes(zip_bytes, allowed_extensions)
        template_sub = (
            load_single_file(template_path, allowed_extensions) if template_path else None
        )
        submissions, template_sub = _auto_detect_template(submissions, template_sub, warnings)
        return submissions, template_sub, warnings
    raise FileLoadError(f"Input path must be a folder or a .zip file: {target_path}")


def load_uploaded_items(
    file_items: Iterable[tuple[str, bytes]],
    zip_items: Iterable[tuple[str, bytes]] = (),
    template_item: Optional[tuple[str, bytes]] = None,
    allowed_extensions: Optional[list[str]] = None,
) -> tuple[list[Submission], Optional[Submission], list[str]]:
    """Load submissions from raw (filename, bytes) tuples (used by Flask uploads).

    Why: Decouples engine loading from Werkzeug/Flask request objects for clean testing.
    Time complexity: O(T) where T is total uploaded bytes.
    """
    used_ids: set[str] = set()
    submissions: list[Submission] = []
    warnings: list[str] = []

    for fname, raw_bytes in file_items:
        if not fname:
            continue
        if fname.lower().endswith(".zip"):
            zip_subs, zip_warns = load_from_zip_bytes(raw_bytes, allowed_extensions, used_ids)
            submissions.extend(zip_subs)
            warnings.extend(zip_warns)
            continue
        if is_ignored_path(fname, allowed_extensions):
            skip_msg = _skip_warning_for_path(fname, allowed_extensions)
            warnings.append(skip_msg or f"Skipped unsupported or hidden file: {fname}")
            continue
        if len(submissions) >= config.MAX_UPLOAD_FILES:
            raise FileLoadError(f"Upload exceeds maximum of {config.MAX_UPLOAD_FILES} files.")
        try:
            submissions.append(_build_submission(fname, raw_bytes, used_ids))
        except FileLoadError as exc:
            # Propagate explicit size-limit errors; turn corrupt-file parse errors into skip warnings
            if "exceeds the" in str(exc):
                raise
            warnings.append(f"Skipped '{sanitize_filename(fname)}': {exc}")

    for zname, zbytes in zip_items:
        if not zname:
            continue
        zip_subs, zip_warns = load_from_zip_bytes(zbytes, allowed_extensions, used_ids)
        submissions.extend(zip_subs)
        warnings.extend(zip_warns)

    if len(submissions) > config.MAX_UPLOAD_FILES:
        raise FileLoadError(f"Upload exceeds maximum of {config.MAX_UPLOAD_FILES} files.")

    submissions.sort(key=lambda s: s.id.lower())

    template_sub = None
    if template_item is not None and template_item[0]:
        t_name, t_bytes = template_item
        if is_ignored_path(t_name, allowed_extensions):
            raise FileLoadError(f"Template file '{t_name}' does not have an allowed extension.")
        template_sub = _build_submission(t_name, t_bytes, set())

    submissions, template_sub = _auto_detect_template(submissions, template_sub, warnings)
    return submissions, template_sub, warnings
