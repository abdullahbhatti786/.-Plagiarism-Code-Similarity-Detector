"""End-to-end integration tests across all supported languages and datasets."""

import os
from pathlib import Path

import config
from cli import format_cli_report
from engine.file_loader import load_from_path
from engine.report import analyze_submissions

BASE = Path(config.BASE_DIR)


def test_sample_data_cpp_matches_expected():
    cpp_dir = BASE / "sample_data_cpp"
    tpl_path = cpp_dir / "template.cpp"
    subs, tpl, warnings = load_from_path(str(cpp_dir), template_path=str(tpl_path))
    assert len(subs) == 13
    assert tpl is not None and tpl.language == "cpp"
    assert warnings == []

    report = analyze_submissions(subs, template=tpl, threshold=config.THRESHOLD, warnings=warnings)
    assert [l["id"] for l in report["languages"]] == ["cpp"]

    group_sets = [set(g["members"]) for g in report["groups"]]
    assert {"c01_ali", "c02_sara", "c03_hamza"} in group_sets
    assert {"c04_noor", "c05_usman"} in group_sets
    assert {"c10_chain1", "c11_chain2", "c12_chain3"} in group_sets
    assert len(group_sets) == 3

    grouped = set().union(*group_sets)
    for indep in ("c06_ayesha", "c07_bilal", "c09_fatima", "c13_unterminated"):
        assert indep not in grouped

    assert report["files"]["c13_unterminated"]["mode"] == "fallback"
    assert report["file_statuses"]["c08_omar"] == "Not enough data"
    for p in report["pairs"]:
        if "c09_fatima" in (p["file_a"], p["file_b"]):
            assert p["final_score"] < config.THRESHOLD

    # Separate C++ mass-copy subfolder (6 copies + 4 independent)
    mc_subs, mc_tpl, mc_warn = load_from_path(str(cpp_dir / "mass_copy"))
    assert len(mc_subs) == 10
    assert mc_tpl is None
    mc_rep = analyze_submissions(mc_subs, threshold=config.THRESHOLD, warnings=mc_warn)
    assert mc_rep["groups"] == []
    assert len(mc_rep["mass_similarity_alerts"]) == 1
    assert set(mc_rep["mass_similarity_alerts"][0]["files"]) == {f"mc0{i}_copy{i}" for i in range(1, 7)}


def test_sample_data_java_and_js_match_expected():
    for folder, expected_lang, tpl_name, copied_group, indep_ids, short_id in (
        (
            "sample_data_java",
            "java",
            "template.java",
            {"j01_copied_a", "j02_copied_b", "j05_reordered"},
            ("j03_independent", "j04_other", "j06_dijkstra", "j07_template_only"),
            "j08_short",
        ),
        (
            "sample_data_js",
            "javascript",
            "template.js",
            {"js01_copied_a", "js02_copied_b", "js05_reordered"},
            ("js03_independent", "js04_other", "js06_trie", "js07_template_only"),
            "js08_short",
        ),
    ):
        subs, tpl, warnings = load_from_path(str(BASE / folder))
        assert len(subs) == 8
        assert tpl is not None and tpl.filename == tpl_name
        assert len(warnings) == 1

        report = analyze_submissions(subs, template=tpl, threshold=config.THRESHOLD, warnings=warnings)
        assert [l["id"] for l in report["languages"]] == [expected_lang]
        group_sets = [set(g["members"]) for g in report["groups"]]
        assert group_sets == [copied_group]
        assert report["file_statuses"][short_id] == "Not enough data"
        grouped = set().union(*group_sets)
        for uid in indep_ids:
            assert uid not in grouped


def test_sample_data_notebooks_matches_expected():
    nb_dir = BASE / "sample_data_notebooks"
    subs, tpl, warnings = load_from_path(str(nb_dir))
    assert len(subs) == 7
    assert tpl is None
    assert len(warnings) == 1
    assert any("nb06_corrupt.ipynb" in w for w in warnings)

    report = analyze_submissions(subs, threshold=config.THRESHOLD, warnings=warnings)
    assert [l["id"] for l in report["languages"]] == ["python"]
    assert report["file_statuses"]["nb05_markdown_only"] == "Not enough data"
    group_sets = [set(g["members"]) for g in report["groups"]]
    assert group_sets == [{"nb01_ali", "nb02_sara", "nb03_hamza"}]


def test_sample_data_text_matches_expected():
    txt_dir = BASE / "sample_data_text"
    subs, tpl, warnings = load_from_path(str(txt_dir))
    assert len(subs) == 18
    assert tpl is not None and tpl.filename == "template.txt"
    assert len(warnings) == 1

    report = analyze_submissions(subs, template=tpl, threshold=config.THRESHOLD, warnings=warnings)
    assert [l["id"] for l in report["languages"]] == ["text"]
    assert report["languages"][0]["unit_label"] == "sentences"

    group_sets = [set(g["members"]) for g in report["groups"]]
    assert {
        "t01_ali",
        "t02_sara",
        "t03_hamza",
        "t09_commas",
        "t10_uppercase",
        "t11_synonym10",
        "t12_reordered_filler",
    } in group_sets
    assert {"t04_noor", "t05_usman"} in group_sets
    assert {"t13_chain1", "t14_chain2", "t15_chain3"} in group_sets
    assert len(group_sets) == 3

    grouped = set().union(*group_sets)
    for ungrouped in ("t06_ayesha", "t07_bilal", "t08_omar", "t16_question_only", "t17_shared_def", "t18_reworded"):
        assert ungrouped not in grouped

    assert report["file_statuses"]["t08_omar"] == "Not enough data"
    for target in ("t02_sara", "t09_commas", "t10_uppercase"):
        pair = next(p for p in report["pairs"] if {p["file_a"], p["file_b"]} == {"t01_ali", target})
        assert pair["final_score"] >= 95.0
        assert pair["unit_label"] == "sentences"

    noor_usman = next(p for p in report["pairs"] if {p["file_a"], p["file_b"]} == {"t04_noor", "t05_usman"})
    assert noor_usman["final_score"] >= 95.0

    for uid in ("t16_question_only", "t17_shared_def", "t18_reworded"):
        assert all(
            p["final_score"] < config.THRESHOLD
            for p in report["pairs"]
            if uid in (p["file_a"], p["file_b"])
        )


def test_cross_language_isolation_and_determinism():
    all_subs = []
    for folder in (
        "sample_data",
        "sample_data_cpp",
        "sample_data_java",
        "sample_data_js",
        "sample_data_text",
    ):
        subs, _, _ = load_from_path(str(BASE / folder))
        # Avoid loading template.py/template.cpp (already excluded when auto-detected or skip explicit templates)
        all_subs.extend(subs)

    runs = [analyze_submissions(all_subs, threshold=config.THRESHOLD) for _ in range(3)]
    first = runs[0]

    # Never compare files from different language groups
    for p in first["pairs"]:
        lang_a = first["files"][p["file_a"]]["language"]
        lang_b = first["files"][p["file_b"]]["language"]
        assert lang_a == lang_b == p["language"]

    # Check determinism across 3 runs
    for r in runs[1:]:
        assert r["summary"]["pairs_flagged"] == first["summary"]["pairs_flagged"]
        assert r["summary"]["groups_count"] == first["summary"]["groups_count"]
        assert [(p["file_a"], p["file_b"], p["final_score"]) for p in r["pairs"]] == [
            (p["file_a"], p["file_b"], p["final_score"]) for p in first["pairs"]
        ]
        assert [g["members"] for g in r["groups"]] == [g["members"] for g in first["groups"]]


def test_python_baseline_output_matches_phase0():
    baseline_path = BASE / "audit" / "baseline_python.txt"
    assert baseline_path.exists()
    expected_lines = [
        ln for ln in baseline_path.read_text(encoding="utf-8").splitlines() if not ln.startswith("Files scanned:")
    ]

    subs, tpl, warnings = load_from_path(
        str(BASE / "sample_data"), template_path=str(BASE / "sample_data" / "template.py")
    )
    report = analyze_submissions(subs, template=tpl, threshold=config.THRESHOLD, warnings=warnings)
    actual_lines = [
        ln for ln in format_cli_report(report).splitlines() if not ln.startswith("Files scanned:")
    ]
    assert actual_lines == expected_lines
