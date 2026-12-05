"""End-to-end integration tests for CodeSleuth on sample_data and CLI."""

import os

import config
from cli import main as cli_main
from engine.file_loader import load_from_path
from engine.report import analyze_submissions


SAMPLE_DIR = os.path.join(config.BASE_DIR, "sample_data")
TEMPLATE_PATH = os.path.join(SAMPLE_DIR, "template.py")


def test_sample_data_full_pipeline():
    submissions, template_sub, warnings = load_from_path(
        SAMPLE_DIR, template_path=TEMPLATE_PATH
    )
    assert len(submissions) == 12
    assert template_sub is not None

    report = analyze_submissions(
        submissions,
        template=template_sub,
        threshold=config.THRESHOLD,
        k=config.K,
        warnings=warnings,
    )

    group_sets = [set(g["members"]) for g in report["groups"]]
    assert {"s01_ali", "s02_sara", "s03_hamza"} in group_sets
    assert {"s06_noor", "s07_usman", "s08_zain"} in group_sets
    assert len(group_sets) == 2

    all_grouped = set().union(*group_sets)
    for independent_id in ("s04_ayesha", "s05_bilal", "s09_fatima", "s11_hira"):
        assert independent_id not in all_grouped

    assert report["file_statuses"]["s10_omar"] == "Not enough data"
    for p in report["pairs"]:
        if "s10_omar" in (p["file_a"], p["file_b"]):
            assert p["risk"] == "Not enough data"

    # s09_fatima submitted only template code -> should never be flagged
    for p in report["pairs"]:
        if "s09_fatima" in (p["file_a"], p["file_b"]):
            assert p["final_score"] < config.THRESHOLD

    # s12_danish (for -> while rewrite of s04_ayesha) is a known hard case:
    # partially detected (Low) rather than High
    pair_04_12 = next(
        (
            p
            for p in report["pairs"]
            if {p["file_a"], p["file_b"]} == {"s04_ayesha", "s12_danish"}
        ),
        None,
    )
    assert pair_04_12 is not None
    assert pair_04_12["risk"] == "Low"
    assert pair_04_12["final_score"] < config.THRESHOLD


def test_cli_runs_cleanly_on_sample_data(capsys):
    exit_code = cli_main([SAMPLE_DIR, "--template", TEMPLATE_PATH])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "CodeSleuth" in captured.out
    assert "s01_ali" in captured.out
    assert "s06_noor" in captured.out
    assert "Not enough data" in captured.out


def test_cli_shows_mass_similarity_alert_on_mass_copy_dataset(capsys):
    mass_dir = os.path.join(config.BASE_DIR, "sample_data_mass_copy")
    exit_code = cli_main([mass_dir])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "MASS SIMILARITY ALERT" in captured.out
    assert "6 files are nearly identical" in captured.out
    assert "m01_copy1" in captured.out
    assert "m06_copy6" in captured.out
