"""Unit tests for .ipynb extractor, .docx extractor, and prose normalizer."""

import io
import json
import zipfile
import pytest

from engine.file_loader import FileLoadError, Submission, load_uploaded_items
from engine.extractors.ipynb_reader import extract_ipynb
from engine.extractors.docx_reader import extract_docx
from engine.prose_normalizer import normalize_prose, split_sentences
from engine.report import analyze_submissions


def _build_minimal_docx(body_xml: str, extra_entries: dict[str, bytes] | None = None) -> bytes:
    """Build a minimal valid .docx ZIP archive using stdlib zipfile only."""
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/>'
            "</Types>",
        )
        zf.writestr("word/document.xml", doc_xml.encode("utf-8"))
        if extra_entries:
            for name, content in extra_entries.items():
                zf.writestr(name, content)
    return buf.getvalue()


def test_ipynb_extracts_string_and_list_sources_and_drops_magics():
    nb = {
        "cells": [
            {"cell_type": "markdown", "source": ["# Ignore heading\n", "Explain algorithm"]},
            {"cell_type": "code", "source": "%matplotlib inline\n!pip install numpy\nx = 10\ny = 20\n"},
            {"cell_type": "code", "source": ["%%time\n", "def add(a, b):\n", "    return a + b\n"]},
        ],
        "nbformat": 4,
    }
    ext = extract_ipynb(json.dumps(nb).encode("utf-8"), "hw.ipynb")
    assert "%matplotlib" not in ext.display_text
    assert "!pip" not in ext.display_text
    assert "Ignore heading" not in ext.display_text
    assert "def add(a, b):" in ext.display_text
    assert ext.metadata["code_cells"] == 2


def test_ipynb_bad_json_and_zero_code_cells():
    with pytest.raises(FileLoadError):
        extract_ipynb(b"{not valid json", "broken.ipynb")

    nb_empty = {"cells": [{"cell_type": "markdown", "source": "Just notes."}], "nbformat": 4}
    subs, _, _ = load_uploaded_items(
        [("empty_nb.ipynb", json.dumps(nb_empty).encode("utf-8")), ("other.py", b"x = 1\n" * 20)]
    )
    rep = analyze_submissions(subs)
    assert rep["file_statuses"]["empty_nb"] == "Not enough data"


def test_docx_paragraphs_tables_tabs_and_line_breaks():
    body = (
        "<w:p><w:r><w:t>First sentence.</w:t><w:tab/><w:t>Second sentence!</w:t></w:r></w:p>"
        "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Table cell one.</w:t><w:br/><w:t>Next line?</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
    )
    docx_bytes = _build_minimal_docx(body)
    ext = extract_docx(docx_bytes, "essay.docx")
    assert ext.lines == [
        "First sentence.",
        "Second sentence!",
        "Table cell one.",
        "Next line?",
    ]


def test_docx_security_blocks_fake_corrupt_xml_bomb_and_zip_bomb():
    # Fake docx (not a zip)
    with pytest.raises(FileLoadError):
        extract_docx(b"Just plain text pretending to be docx", "fake.docx")

    # Corrupt XML inside docx
    bad_xml_zip = io.BytesIO()
    with zipfile.ZipFile(bad_xml_zip, "w") as zf:
        zf.writestr("word/document.xml", b"<w:document><unclosed></w:document>")
    with pytest.raises(FileLoadError):
        extract_docx(bad_xml_zip.getvalue(), "corrupt_xml.docx")

    # XML DOCTYPE / ENTITY bomb
    bomb_xml = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "boom">]><w:document/>'
    bomb_zip = io.BytesIO()
    with zipfile.ZipFile(bomb_zip, "w") as zf:
        zf.writestr("word/document.xml", bomb_xml)
    with pytest.raises(FileLoadError):
        extract_docx(bomb_zip.getvalue(), "xml_bomb.docx")

    # Zip bomb (huge repetitive XML exceeding 100:1 compression ratio)
    huge_xml = (
        '<?xml version="1.0"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        + ("<w:p><w:r><w:t>" + ("A" * 50000) + "</w:t></w:r></w:p>") * 10
        + "</w:body></w:document>"
    ).encode("utf-8")
    zbomb = io.BytesIO()
    with zipfile.ZipFile(zbomb, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", huge_xml)
    with pytest.raises(FileLoadError):
        extract_docx(zbomb.getvalue(), "zip_bomb.docx")


def test_sentence_splitter_handles_abbreviations_and_decimals():
    text = (
        "Dr. Smith tested e.g. 3.14 and Fig. 2 vs. baseline. "
        "Mr. Ali agreed, i.e. results improved! Did Mrs. Noor check etc. today?"
    )
    sents = split_sentences(text)
    assert len(sents) == 3
    assert sents[0].startswith("Dr. Smith")
    assert "3.14" in sents[0]
    assert sents[1].startswith("Mr. Ali")
    assert sents[2].startswith("Did Mrs. Noor")


def test_prose_normalizer_drops_stopwords_and_references_and_matches_txt_with_docx():
    essay = (
        "Data structures organize information efficiently in computer memory across modern software systems. "
        "Hash tables support average constant time lookup for keys using deterministic collision resolution. "
        "Graphs connect related entities using compact adjacency lists rather than sparse quadratic matrices. "
        "Depth first search uses an explicit stack to visit connected components safely without recursion overflow. "
        "Breadth first search explores neighbors level by level using a double ended queue structure. "
        "Dynamic programming stores subproblem results carefully to avoid redundant exponential computation work. "
        "Longest common subsequence compares sequences while preserving relative order despite inserted lines. "
        "Rabin Karp hashes sliding token windows in linear time using modular arithmetic. "
        "Instructors review highlighted similarity blocks carefully before making final academic integrity decisions.\n"
        "References\n"
        "Cormen et al. Introduction to Algorithms 2022."
    )
    nf_full = normalize_prose(
        Submission("t1", "t1.txt", essay, split_sentences(essay), language="text", kind="prose"),
        ignore_references=True,
        ignore_stopwords=True,
    )
    assert all(tok.text != "cormen" for tok in nf_full.tokens)
    assert all(tok.text != "the" for tok in nf_full.tokens)

    # Identical text in .txt and .docx must score ~100% in one group
    body_xml = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in essay.split("\n"))
    docx_bytes = _build_minimal_docx(body_xml)
    subs, _, _ = load_uploaded_items(
        [("student_txt.txt", essay.encode("utf-8")), ("student_doc.docx", docx_bytes)]
    )
    rep = analyze_submissions(subs)
    assert len(rep["pairs"]) == 1
    assert rep["pairs"][0]["final_score"] >= 99.0
    assert rep["pairs"][0]["language"] == "text"
    assert len(rep["groups"]) == 1
