"""Language and file-type registry for CodeSleuth.

Maps each supported file extension to its language group, kind ("code" or
"prose"), extractor function (raw bytes -> display text + metadata), normalizer
function (display text -> NormalizedFile), and detection profile.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from typing import Callable, Optional

import config
from engine.normalizer import normalize_submission


@dataclass
class ExtractedContent:
    """Output of a file extractor before normalization.

    Why: Separates reading/decoding a format (plain text, .ipynb JSON, .docx XML)
    from tokenizing and normalizing its content.
    Time complexity: O(L) where L is the number of display lines/units.
    """

    display_text: str
    lines: list[str]
    metadata: dict = field(default_factory=dict)


class FileLoadError(ValueError):
    """Raised when uploaded files violate safety limits or fail safe extraction."""


@dataclass(frozen=True)
class LanguageSpec:
    """Registry entry describing how one file extension is processed.

    Why: Allows adding new languages or document types in one place without
    duplicating routing logic across loader, engine, CLI, and Flask.
    Time complexity: O(1).
    """

    extension: str
    language: str
    kind: str  # "code" or "prose"
    extractor: Callable[[bytes, str], ExtractedContent]
    normalizer: Callable[..., object]
    profile: dict


def decode_plain_text(raw_bytes: bytes, _filename: str = "") -> ExtractedContent:
    """Decode raw source or text bytes as UTF-8 (BOM-safe) with Latin-1 fallback.

    Why: Shared extractor for plain-text code files (.py, .cpp, .c, .java, .js)
    and .txt files, normalizing Windows CRLF line endings.
    Time complexity: O(N) where N is byte length.
    """
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return ExtractedContent(display_text=text, lines=text.splitlines(), metadata={})


def _python_normalizer_adapter(submission, **options):
    """Normalize a Python submission using options from the scan settings.

    Why: Adapts normalize_submission to accept unified keyword options cleanly.
    Time complexity: O(N) where N is source length.
    """
    return normalize_submission(
        submission,
        ignore_imports=options.get("ignore_imports"),
    )


def extract_plain_prose(raw_bytes: bytes, filename: str = "") -> ExtractedContent:
    """Extract a .txt submission into one sentence per line for prose analysis.

    Why: Matches .docx sentence-level units so .txt and .docx files with the
    same text produce identical display units and ~100% similarity.
    Time complexity: O(N) where N is byte length.
    """
    from engine.prose_normalizer import split_sentences

    raw = decode_plain_text(raw_bytes, filename)
    sentences = split_sentences(raw.display_text)
    display_text = "\n".join(sentences)
    return ExtractedContent(
        display_text=display_text,
        lines=sentences,
        metadata={"is_txt": True, "sentences": len(sentences)},
    )


def _prose_normalizer_adapter(submission, **options):
    """Normalize a prose submission (.txt or .docx) using scan settings.

    Why: Adapts normalize_prose to accept unified keyword options cleanly.
    Time complexity: O(N) where N is character length.
    """
    from engine.prose_normalizer import normalize_prose

    return normalize_prose(
        submission,
        ignore_references=options.get("ignore_references"),
        ignore_stopwords=options.get("ignore_stopwords"),
    )


def _extract_ipynb_adapter(raw_bytes: bytes, filename: str = "") -> ExtractedContent:
    """Delegate .ipynb extraction to engine.extractors.ipynb_reader."""
    from engine.extractors.ipynb_reader import extract_ipynb

    return extract_ipynb(raw_bytes, filename)


def _extract_docx_adapter(raw_bytes: bytes, filename: str = "") -> ExtractedContent:
    """Delegate .docx extraction to engine.extractors.docx_reader."""
    from engine.extractors.docx_reader import extract_docx

    return extract_docx(raw_bytes, filename)


def _make_c_like_normalizer(language: str):
    """Build a normalizer adapter bound to one C-style language profile.

    Why: Allows all C, C++, Java, and JavaScript extensions to share one
    single-pass lexer while respecting each language's profile settings.
    Time complexity: O(1) to construct the adapter; O(N) per normalized file.
    """
    def _adapter(submission, **options):
        """Normalize a C-style submission using its registered language profile.

        Why: Delegates uniformly to normalize_c_like with profile-aware defaults.
        Time complexity: O(N) over source character length N.
        """
        from engine.lexers.c_like import normalize_c_like

        default_ignore = bool(config.LANGUAGE_PROFILES[language].get("ignore_imports", True))
        ignore_imports = options.get("ignore_imports", default_ignore)
        return normalize_c_like(submission, language=language, ignore_imports=ignore_imports)

    return _adapter


# Central extension registry
REGISTRY: dict[str, LanguageSpec] = {
    ".py": LanguageSpec(
        extension=".py",
        language="python",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_python_normalizer_adapter,
        profile=config.LANGUAGE_PROFILES["python"],
    ),
    ".ipynb": LanguageSpec(
        extension=".ipynb",
        language="python",
        kind="code",
        extractor=_extract_ipynb_adapter,
        normalizer=_python_normalizer_adapter,
        profile=config.LANGUAGE_PROFILES["python"],
    ),
    ".txt": LanguageSpec(
        extension=".txt",
        language="text",
        kind="prose",
        extractor=extract_plain_prose,
        normalizer=_prose_normalizer_adapter,
        profile=config.LANGUAGE_PROFILES["text"],
    ),
    ".docx": LanguageSpec(
        extension=".docx",
        language="text",
        kind="prose",
        extractor=_extract_docx_adapter,
        normalizer=_prose_normalizer_adapter,
        profile=config.LANGUAGE_PROFILES["text"],
    ),
    ".cpp": LanguageSpec(
        extension=".cpp",
        language="cpp",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("cpp"),
        profile=config.LANGUAGE_PROFILES["cpp"],
    ),
    ".cc": LanguageSpec(
        extension=".cc",
        language="cpp",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("cpp"),
        profile=config.LANGUAGE_PROFILES["cpp"],
    ),
    ".cxx": LanguageSpec(
        extension=".cxx",
        language="cpp",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("cpp"),
        profile=config.LANGUAGE_PROFILES["cpp"],
    ),
    ".hpp": LanguageSpec(
        extension=".hpp",
        language="cpp",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("cpp"),
        profile=config.LANGUAGE_PROFILES["cpp"],
    ),
    ".c": LanguageSpec(
        extension=".c",
        language="c",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("c"),
        profile=config.LANGUAGE_PROFILES["c"],
    ),
    ".h": LanguageSpec(
        extension=".h",
        language="c",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("c"),
        profile=config.LANGUAGE_PROFILES["c"],
    ),
    ".java": LanguageSpec(
        extension=".java",
        language="java",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("java"),
        profile=config.LANGUAGE_PROFILES["java"],
    ),
    ".js": LanguageSpec(
        extension=".js",
        language="javascript",
        kind="code",
        extractor=decode_plain_text,
        normalizer=_make_c_like_normalizer("javascript"),
        profile=config.LANGUAGE_PROFILES["javascript"],
    ),
}


def register_language(spec: LanguageSpec) -> None:
    """Register or update a LanguageSpec in the global extension registry.

    Why: Lets extractor/lexer modules register their supported extensions cleanly.
    Time complexity: O(1).
    """
    REGISTRY[spec.extension.lower()] = spec


def get_language_spec(filename_or_ext: str) -> Optional[LanguageSpec]:
    """Return the LanguageSpec for a filename or extension, or None if unsupported.

    Why: Centralizes case-insensitive extension lookup across loader and pipeline.
    Time complexity: O(1).
    """
    if not filename_or_ext:
        return None
    if filename_or_ext.startswith(".") and "/" not in filename_or_ext and "\\" not in filename_or_ext:
        ext = filename_or_ext.lower()
    else:
        _, ext = os.path.splitext(filename_or_ext)
        ext = ext.lower()
    return REGISTRY.get(ext)


def get_supported_extensions() -> list[str]:
    """Return sorted list of currently registered file extensions.

    Why: Keeps file_loader and UI allow-lists synced automatically with REGISTRY.
    Time complexity: O(E log E) where E is the number of registered extensions.
    """
    return sorted(REGISTRY.keys())


def get_language_group(filename_or_ext: str) -> Optional[str]:
    """Return the language group name (e.g. 'python', 'cpp', 'text') for a file.

    Why: Enables grouping submissions and templates by language group.
    Time complexity: O(1).
    """
    spec = get_language_spec(filename_or_ext)
    return spec.language if spec else None


def unsupported_reason(filename: str) -> str:
    """Return a clear, friendly skip reason for an unsupported file extension.

    Why: Instructors get helpful messages when uploading PDFs, images, or slides.
    Time complexity: O(1).
    """
    _, ext = os.path.splitext(filename)
    ext_lower = ext.lower()
    if ext_lower == ".pdf":
        return "PDF is not supported yet"
    if ext_lower in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".tiff"}:
        return "Images/OCR are not supported yet"
    if ext_lower in {".ppt", ".pptx", ".key"}:
        return "Presentation slides are not supported yet"
    if ext_lower == ".doc":
        return "Legacy .doc format is not supported (please convert to .docx or .txt)"
    if ext_lower:
        return f"File type '{ext_lower}' is not supported"
    return "File has no extension and is not supported"
