"""Safe stdlib-only Word (.docx) text extractor with zip/XML-bomb protection.

Reads word/document.xml using zipfile and xml.etree.ElementTree without
python-docx or external libraries, ignoring headers, footers, comments,
text boxes, and images.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile

import config
from engine.languages import ExtractedContent, FileLoadError
from engine.prose_normalizer import split_sentences

_UNSAFE_XML_RE = re.compile(rb"<!\s*(DOCTYPE|ENTITY)\b", re.IGNORECASE)


def _local_tag(tag: str) -> str:
    """Return the local XML element name without namespace URI.

    Why: Simplifies matching WordprocessingML tags (w:p, w:t, w:tab, w:br).
    Time complexity: O(L) where L is the tag string length.
    """
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _extract_paragraph_text(p_elem: ET.Element) -> str:
    """Collect visible text from runs inside one <w:p> paragraph element.

    Why: Handles w:t text, w:tab as space, and w:br/w:cr as line breaks while
    skipping embedded text boxes (w:txbxContent) and deleted text.
    Time complexity: O(E) where E is XML nodes inside the paragraph.
    """
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        """Recursively collect visible run text inside a paragraph element.

        Why: Skips embedded text boxes, deleted text, and field instructions.
        Time complexity: O(E) over subtree nodes.
        """
        tag = _local_tag(node.tag)
        if tag in ("txbxContent", "delText", "instrText"):
            return
        if tag == "t" and node.text:
            parts.append(node.text)
        elif tag == "tab":
            parts.append(" ")
        elif tag in ("br", "cr"):
            parts.append("\n")
        for child in node:
            walk(child)

    walk(p_elem)
    return "".join(parts)


def _collect_paragraphs(root: ET.Element) -> list[str]:
    """Walk XML body in document order and collect non-empty paragraphs (incl. tables).

    Why: Preserves reading order across regular paragraphs and table cells while
    ignoring text boxes.
    Time complexity: O(N) where N is the total XML elements in document.xml.
    """
    paragraphs: list[str] = []

    def walk(node: ET.Element) -> None:
        """Traverse XML elements in reading order and append paragraph strings.

        Why: Captures body paragraphs and table cells while skipping text boxes.
        Time complexity: O(N) over XML tree nodes.
        """
        tag = _local_tag(node.tag)
        if tag in ("txbxContent",):
            return
        if tag == "p":
            txt = _extract_paragraph_text(node).strip()
            if txt:
                paragraphs.append(txt)
            return
        for child in node:
            walk(child)

    walk(root)
    return paragraphs


def extract_docx(raw_bytes: bytes, filename: str = "") -> ExtractedContent:
    """Safely extract text from a .docx archive into sentence-per-line display text.

    Why: Allows .docx essays/reports to be compared cleanly against .txt and
    other .docx files while blocking zip bombs, XML entity bombs, and corrupt files.
    Time complexity: O(B) where B is uncompressed document.xml byte length.
    """
    label = filename or "document.docx"

    try:
        zf_ctx = zipfile.ZipFile(io.BytesIO(raw_bytes), "r")
    except zipfile.BadZipFile as exc:
        raise FileLoadError(
            f"'{label}' is not a valid .docx archive (corrupted or non-ZIP file)."
        ) from exc

    try:
        with zf_ctx as zf:
            infos = zf.infolist()
            if len(infos) > config.DOCX_MAX_ZIP_ENTRIES:
                raise FileLoadError(
                    f"'{label}' rejected: archive contains too many entries ({len(infos)})."
                )

            entry_names = {info.filename.lower(): info for info in infos}
            if "encryptedpackage" in entry_names or "encryptioninfo" in entry_names:
                raise FileLoadError(
                    f"'{label}' is password-protected or encrypted and cannot be read."
                )

            doc_info = entry_names.get("word/document.xml")
            if doc_info is None:
                raise FileLoadError(
                    f"'{label}' is missing word/document.xml (invalid or corrupted .docx)."
                )

            if doc_info.file_size > config.DOCX_MAX_XML_BYTES:
                raise FileLoadError(
                    f"'{label}' rejected: uncompressed XML exceeds 10 MB safety limit."
                )

            if (
                doc_info.compress_size > 0
                and (doc_info.file_size / doc_info.compress_size) > config.DOCX_MAX_COMPRESSION_RATIO
            ):
                raise FileLoadError(
                    f"'{label}' rejected: suspicious compression ratio (zip bomb protection)."
                )

            try:
                xml_bytes = zf.read(doc_info.filename)
            except RuntimeError as exc:
                raise FileLoadError(
                    f"'{label}' appears to be encrypted or unreadable: {exc}"
                ) from exc

            if len(xml_bytes) > config.DOCX_MAX_XML_BYTES:
                raise FileLoadError(
                    f"'{label}' rejected: uncompressed XML exceeds 10 MB safety limit."
                )
            if (
                doc_info.compress_size > 0
                and (len(xml_bytes) / doc_info.compress_size) > config.DOCX_MAX_COMPRESSION_RATIO
            ):
                raise FileLoadError(
                    f"'{label}' rejected: suspicious compression ratio (zip bomb protection)."
                )
    except zipfile.BadZipFile as exc:
        raise FileLoadError(f"'{label}' is corrupted and cannot be read as .docx.") from exc

    # XML bomb protection: reject DOCTYPE or ENTITY declarations before parsing
    if _UNSAFE_XML_RE.search(xml_bytes):
        raise FileLoadError(
            f"'{label}' rejected: unsafe XML DOCTYPE or ENTITY declaration detected."
        )

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise FileLoadError(f"'{label}' contains malformed XML: {exc}") from exc

    paragraphs = _collect_paragraphs(root)
    joined_text = "\n".join(paragraphs)
    sentences = split_sentences(joined_text)
    display_text = "\n".join(sentences)

    return ExtractedContent(
        display_text=display_text,
        lines=sentences,
        metadata={
            "is_docx": True,
            "paragraphs": len(paragraphs),
            "sentences": len(sentences),
        },
    )
