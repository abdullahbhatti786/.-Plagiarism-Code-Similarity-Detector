"""Tests for text-mode evidence blocks (Improvement 1)."""

import os
import tempfile

import config
from app import app
from engine.file_loader import Submission, load_from_folder
from engine.report import analyze_submissions


def _make_text_sub(fid: str, text: str) -> Submission:
    """Create a text Submission from raw string for unit testing (O(N))."""
    return Submission(
        id=fid,
        filename=f"{fid}.txt",
        raw_text=text,
        lines=text.splitlines(),
        language="text",
        extension=".txt",
    )


def test_sample_data_text_disguised_pairs_have_evidence_blocks():
    """Comma, uppercase, and reordered-filler pairs in sample_data_text have blocks."""
    subs, tmpl, warns = load_from_folder("sample_data_text")
    report = analyze_submissions(subs, template=tmpl, warnings=warns)
    by_pair = {tuple(sorted((p["file_a"], p["file_b"]))): p for p in report["pairs"]}

    for a, b in [
        ("t01_ali", "t09_commas"),
        ("t01_ali", "t10_uppercase"),
        ("t09_commas", "t10_uppercase"),
        ("t01_ali", "t12_reordered_filler"),
        ("t09_commas", "t11_synonym10"),
    ]:
        key = tuple(sorted((a, b)))
        pair = by_pair[key]
        assert pair["num_blocks"] >= 1, f"{key} has no blocks"
        assert pair["longest_block"] > 0, f"{key} has longest_block == 0"
        assert len(pair["blocks"]) == pair["num_blocks"]


def test_comma_disguised_essay_blocks_cover_most_of_essay():
    """Replacing every period with a comma still yields word-level evidence blocks."""
    sentences = [
        "Distributed consensus protocols allow independent nodes to agree on a shared log.",
        "Leader election ensures only one coordinator proposes entries during each term.",
        "Heartbeat messages prevent followers from starting unnecessary new elections.",
        "Log replication copies commands from the leader to every follower machine.",
        "Safety guarantees ensure committed entries survive network partitions and crashes.",
        "Snapshotting compacts old log segments so recovery remains fast after restarts.",
        "Quorum intersections prevent split brain decisions across disconnected clusters.",
        "State machine execution applies committed operations in deterministic order.",
    ]
    orig = " ".join(sentences)
    commas = orig.replace(".", ",")
    sub_a = _make_text_sub("orig", orig)
    sub_b = _make_text_sub("commas", commas)
    report = analyze_submissions([sub_a, sub_b])
    pair = report["pairs"][0]
    assert pair["final_score"] >= 85.0
    assert pair["num_blocks"] >= 1
    assert pair["longest_block"] >= 40


def test_shuffled_and_filler_essays_have_sentence_evidence_blocks():
    """Shuffled sentences and interleaved filler sentences produce evidence blocks."""
    sentences = [
        "Relational databases organize structured records inside normalized tables.",
        "Primary keys uniquely identify every tuple stored inside a relation.",
        "Foreign keys enforce referential integrity across connected parent tables.",
        "Balanced tree indexes accelerate range queries over large disk pages.",
        "Query optimizers estimate join cardinalities before picking execution plans.",
        "Write ahead logging guarantees durability when unexpected power failures occur.",
        "Two phase locking prevents dirty reads between concurrent transactions.",
        "Materialized views precompute expensive aggregations for analytical dashboards.",
    ]
    orig = "\n".join(sentences)
    shuffled = "\n".join(reversed(sentences))
    filler = "\n".join(
        s + f"\nMoreover this supplementary remark number {i} adds extra padding words."
        for i, s in enumerate(sentences)
    )

    rep_shuf = analyze_submissions([_make_text_sub("a", orig), _make_text_sub("b", shuffled)])
    p_shuf = rep_shuf["pairs"][0]
    assert p_shuf["num_blocks"] >= 1
    assert p_shuf["longest_block"] >= 1
    covered_a = set()
    for blk in p_shuf["blocks"]:
        covered_a.update(range(blk["a_start"], blk["a_end"] + 1))
    assert len(covered_a) >= 6

    rep_fill = analyze_submissions([_make_text_sub("a", orig), _make_text_sub("b", filler)])
    p_fill = rep_fill["pairs"][0]
    assert p_fill["num_blocks"] >= 1
    assert p_fill["longest_block"] >= 4


def test_independent_essays_have_no_blocks():
    """Two completely unrelated essays produce zero matching blocks."""
    essay_a = (
        "Photosynthesis converts solar radiation into chemical energy inside plant chloroplasts. "
        "Chlorophyll pigments absorb blue and red wavelengths while reflecting green light. "
        "Stomata regulate carbon dioxide intake and water vapor transpiration across leaves. "
        "Calvin cycle enzymes fix atmospheric carbon into stable carbohydrate molecules. "
        "Root xylem vessels transport dissolved minerals upward from moist garden soil. "
        "Seasonal autumn temperatures trigger pigment breakdown across deciduous forest canopies."
    )
    essay_b = (
        "Medieval cathedral masons carved limestone arches using wooden centering frames. "
        "Flying buttresses transferred lateral roof thrust outward toward heavy stone piers. "
        "Stained glass artisans fused metallic oxides into glowing cobalt and ruby windows. "
        "Bell towers housed bronze chimes cast by traveling foundry guilds across Europe. "
        "Cloister gardens surrounded tranquil courtyards reserved for monastic manuscript study. "
        "Vaulted stone ceilings improved acoustic resonance during choral liturgical services."
    )
    report = analyze_submissions([_make_text_sub("bio", essay_a), _make_text_sub("arch", essay_b)])
    if report["pairs"]:
        assert report["pairs"][0]["num_blocks"] == 0
        assert report["pairs"][0]["blocks"] == []


def test_pair_detail_renders_word_blocks_for_comma_pair():
    """Flask pair detail page renders jump chips and word highlights for comma-disguised pair."""
    subs, tmpl, warns = load_from_folder("sample_data_text")
    report = analyze_submissions(subs, template=tmpl, warnings=warns)
    with tempfile.TemporaryDirectory() as tmpdir:
        orig_runs = config.RUNS_DIR
        config.RUNS_DIR = tmpdir
        try:
            from engine.report import save_run

            run_id = save_run(report, runs_dir=tmpdir)
            client = app.test_client()
            resp = client.get(f"/pair/{run_id}/t01_ali/t09_commas")
            assert resp.status_code == 200
            html = resp.get_data(as_text=True)
            assert "Block 1" in html
            assert "blk-0" in html
        finally:
            config.RUNS_DIR = orig_runs
