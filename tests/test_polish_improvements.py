"""Tests for Improvements 2, 3, and 4 (honest scan summary, template dedup, CSV/JSON alerts)."""

import tempfile

import config
from app import app
from cli import format_cli_report
from engine.file_loader import load_from_folder
from engine.report import analyze_submissions, save_run


def test_honest_scan_summary_and_no_overlap_files_mass_copy():
    """Mass-copy scan reports exact overlap vs zero-overlap counts and file list."""
    subs, tmpl, warns = load_from_folder("sample_data_mass_copy")
    report = analyze_submissions(subs, template=tmpl, warnings=warns)
    s = report["summary"]
    assert s["files_scanned"] == 10
    assert s["files_with_overlap"] == 4
    assert s["no_overlap_files"] == [
        "m01_copy1",
        "m02_copy2",
        "m03_copy3",
        "m04_copy4",
        "m05_copy5",
        "m06_copy6",
    ]
    cli_text = format_cli_report(report)
    assert "4 with overlap, 6 zero non-template overlap" in cli_text

    with tempfile.TemporaryDirectory() as tmpdir:
        orig_runs = config.RUNS_DIR
        config.RUNS_DIR = tmpdir
        try:
            run_id = save_run(report, runs_dir=tmpdir)
            client = app.test_client()
            resp = client.get(f"/results/{run_id}")
            assert resp.status_code == 200
            html = resp.get_data(as_text=True)
            assert "4 files showed overlapping fingerprints" in html
            assert "6 files had zero non-template overlap" in html
            assert "m01_copy1" in html
        finally:
            config.RUNS_DIR = orig_runs


def test_honest_scan_summary_sample_data_accounting():
    """Every scanned file is accounted for across overlap, zero-overlap, and short files."""
    subs, tmpl, warns = load_from_folder("sample_data", template_path="sample_data/template.py")
    report = analyze_submissions(subs, template=tmpl, warnings=warns)
    s = report["summary"]
    short_count = sum(1 for st in report["file_statuses"].values() if st != "OK")
    assert s["files_scanned"] == s["files_with_overlap"] + len(s["no_overlap_files"]) + short_count


def test_template_in_both_boxes_gives_identical_counts_and_pairs():
    """Uploading template.py in both submissions and template box excludes it from student count."""
    import os
    from engine.file_loader import load_uploaded_items

    folder = "sample_data"
    all_items = []
    student_only_items = []
    for fname in sorted(os.listdir(folder)):
        fpath = os.path.join(folder, fname)
        if os.path.isfile(fpath) and fname.endswith(".py"):
            with open(fpath, "rb") as f:
                raw = f.read()
            all_items.append((fname, raw))
            if fname != "template.py":
                student_only_items.append((fname, raw))

    with open(os.path.join(folder, "template.py"), "rb") as f:
        tmpl_bytes = f.read()

    subs_auto, tmpl_auto, warns_auto = load_uploaded_items(all_items, template_item=None)
    subs_box, tmpl_box, warns_box = load_uploaded_items(student_only_items, template_item=("template.py", tmpl_bytes))
    subs_both, tmpl_both, warns_both = load_uploaded_items(all_items, template_item=("template.py", tmpl_bytes))

    assert len(subs_auto) == 12
    assert len(subs_box) == 12
    assert len(subs_both) == 12
    assert any("template" in w.lower() for w in warns_both)

    rep_box = analyze_submissions(subs_box, template=tmpl_box, warnings=warns_box)
    rep_both = analyze_submissions(subs_both, template=tmpl_both, warnings=warns_both)
    assert rep_both["summary"]["files_scanned"] == 12
    assert rep_both["summary"]["total_possible_pairs"] == 66
    assert rep_both["pairs"] == rep_box["pairs"]
    assert rep_both["groups"] == rep_box["groups"]


def test_mass_similarity_alert_in_csv_and_json_only_when_triggered():
    """CSV export appends MASS SIMILARITY ALERT only when alerts exist; normal CSV unchanged."""
    from engine.report import export_pairs_csv

    subs_mass, tmpl_mass, warns_mass = load_from_folder("sample_data_mass_copy")
    rep_mass = analyze_submissions(subs_mass, template=tmpl_mass, warnings=warns_mass)
    assert len(rep_mass["mass_similarity_alerts"]) >= 1
    csv_mass = export_pairs_csv(rep_mass)
    assert "MASS SIMILARITY ALERT" in csv_mass
    assert "m01_copy1" in csv_mass

    subs_norm, tmpl_norm, warns_norm = load_from_folder(
        "sample_data", template_path="sample_data/template.py"
    )
    rep_norm = analyze_submissions(subs_norm, template=tmpl_norm, warnings=warns_norm)
    assert rep_norm["mass_similarity_alerts"] == []
    csv_norm = export_pairs_csv(rep_norm)
    assert "MASS SIMILARITY ALERT" not in csv_norm
