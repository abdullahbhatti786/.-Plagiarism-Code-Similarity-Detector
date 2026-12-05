"""Tests for punctuation-independent prose ordered LCS and chunk containment (FIX 1)."""

import time
from pathlib import Path

import config
from engine.file_loader import Submission, load_uploaded_items
from engine.prose_normalizer import split_sentences
from engine.report import analyze_submissions

BASE = Path(config.BASE_DIR)


def _prose_sub(fid: str, fname: str, text: str) -> Submission:
    return Submission(
        fid,
        fname,
        text,
        split_sentences(text),
        language="text",
        kind="prose",
        extension=".txt",
    )


def _base_single_para() -> tuple[str, list[str]]:
    raw = (BASE / "sample_data_text/t01_ali.txt").read_text(encoding="utf-8")
    body = raw.split("\nReferences\n")[0].strip()
    sents = split_sentences(body)
    return " ".join(sents), sents


def _swap_syns(txt: str, target_ratio: float) -> str:
    syns = {
        "Hash": "Dictionary", "hash": "digest", "tables": "structures", "support": "provide",
        "average": "typical", "constant": "fixed", "insertion": "adding", "deletion": "removal",
        "lookup": "search", "operations": "tasks", "stay": "remain", "bounded": "limited",
        "below": "under", "threshold": "cutoff", "limits": "bounds", "effective": "good",
        "distributes": "spreads", "keys": "identifiers", "uniformly": "evenly", "across": "over",
        "buckets": "slots", "minimizes": "reduces", "chains": "links", "dense": "heavy",
        "stores": "keeps", "colliding": "clashing", "entries": "items", "inside": "within",
        "dynamic": "resizable", "arrays": "lists", "anchored": "attached", "resolves": "handles",
        "collisions": "clashes", "probing": "checking", "sequential": "consecutive", "double": "dual",
        "doubles": "expands", "existing": "current", "whenever": "when", "occupancy": "usage",
        "crosses": "exceeds", "Adjacency": "Neighbor", "sparse": "thin", "graphs": "networks",
        "cleanly": "neatly", "compact": "small", "vertex": "node", "memory": "storage",
        "scales": "grows", "linearly": "proportionally", "edges": "links", "Depth": "Branch",
        "explores": "visits", "branches": "paths", "recursively": "repeatedly", "explicit": "manual",
        "stack": "pile", "connected": "linked", "components": "groups", "detect": "find",
        "Breadth": "Level", "visits": "inspects", "vertices": "nodes", "distance": "hop",
        "layer": "tier", "queue": "line", "recovers": "finds", "shortest": "minimal",
        "Careful": "Thorough", "benchmark": "timing", "experiments": "tests", "verify": "confirm",
        "empirical": "observed", "runtime": "execution", "growth": "scaling", "matches": "equals",
        "theoretical": "formal", "predictions": "estimates", "random": "arbitrary", "inputs": "cases",
    }
    words = txt.split()
    goal = int(round(len(words) * target_ratio))
    done = 0
    for i, w in enumerate(words):
        if done >= goal:
            break
        p = w[-1] if w[-1] in ".,!" else ""
        stem = w[:-1] if p else w
        if stem in syns:
            words[i] = syns[stem] + p
            done += 1
    return " ".join(words)


def test_prose_formatting_disguises_commas_uppercase_shuffled_filler():
    base, sents = _base_single_para()

    # 1. Full stops replaced by commas (>= 85%)
    commas = base.replace(".", ",")
    r_commas = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("c", "c.txt", commas)])
    assert r_commas["pairs"][0]["final_score"] >= 85.0
    assert r_commas["pairs"][0]["risk"] == "High"

    # 2. All uppercased and punctuation removed (>= 90%)
    upper = "".join(ch for ch in base.upper() if ch.isalnum() or ch.isspace())
    r_upper = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("u", "u.txt", upper)])
    assert r_upper["pairs"][0]["final_score"] >= 90.0

    # 3. Sentences shuffled (>= 70%)
    shuffled = " ".join(sents[i] for i in [5, 1, 8, 3, 9, 0, 6, 2, 7, 4])
    r_shuf = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("s", "s.txt", shuffled)])
    assert r_shuf["pairs"][0]["final_score"] >= 70.0

    # 4. Filler sentence inserted after every sentence (>= 55%)
    filler = " ".join(
        s + " Additional classroom benchmarks demonstrate stable execution overhead across inputs."
        for s in sents
    )
    r_fill = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("f", "f.txt", filler)])
    assert r_fill["pairs"][0]["final_score"] >= 55.0


def test_prose_synonyms_and_full_reword_honest_boundaries():
    base, _ = _base_single_para()

    # 10% synonym swap stays at least Medium (>= 55%)
    r_10 = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("s10", "s10.txt", _swap_syns(base, 0.10))])
    assert r_10["pairs"][0]["final_score"] >= config.THRESHOLD

    # 40% synonym swap stays NOT flagged (< 55%)
    r_40 = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("s40", "s40.txt", _swap_syns(base, 0.40))])
    score_40 = r_40["pairs"][0]["final_score"] if r_40["pairs"] else 0.0
    assert score_40 < config.THRESHOLD

    # Fully reworded essay stays NOT flagged (< 55%)
    full_reword = (
        "Associative dictionaries guarantee rapid insertions, updates, and queries when load percentages stay controlled. "
        "Well-crafted mapping formulas spread identifiers evenly throughout containers to prevent clustered lookups. "
        "Linked containers keep clashing records inside chained vectors attached per index slot. "
        "Probing strategies avoid extra pointers by inspecting nearby cells using linear, quadratic, or secondary steps. "
        "Capacity expansion doubles allocated arrays and reinserts records once fullness passes seventy percent. "
        "Neighbor arrays depict thin networks economically via compact per-node lists growing alongside edge counts. "
        "Recursive or stack-driven walks follow deep corridors to isolate clusters and catch cyclic loops. "
        "Layer-by-layer traversal scans unweighted links using FIFO lines to obtain minimal hop routes. "
        "Measured latency experiments confirm real execution times track formal asymptotic bounds under varied data."
    )
    r_rew = analyze_submissions([_prose_sub("b", "b.txt", base), _prose_sub("rew", "rew.txt", full_reword)])
    score_rew = r_rew["pairs"][0]["final_score"] if r_rew["pairs"] else 0.0
    assert score_rew < config.THRESHOLD


def test_prose_false_positives_independent_definition_template_short():
    indep = [
        ("e1", "Quicksort selects a pivot item carefully to partition unsorted collections recursively into smaller and larger regions across memory buffers. Partitioning runs linearly per recursion level while average logarithmic depth achieves strong throughput on randomized vectors. Tail recursion elimination lowers stack overhead whenever subarrays shrink unevenly during pathological pivot selections."),
        ("e2", "Merge sort guarantees worst case n log n complexity regardless of input permutation because halving always splits lists symmetrically. Merging two ordered runs sequentially produces stable output useful for multi-column database record ordering. Temporary buffer allocation trades linear extra space in exchange for predictable latency bounds."),
        ("e3", "Heapsort treats an array implicitly as an almost complete binary tree satisfying max-heap parent dominance at every node index. Building the initial heap takes linear time from bottom up before repeatedly extracting root maxima onto sorted array tails. Constant auxiliary space makes heapsort attractive inside embedded firmware facing strict RAM ceilings."),
        ("e4", "Insertion sort shifts larger sorted elements rightward one position until each incoming card settles into its proper slot. On nearly sorted logs or tiny partitions under sixteen keys, insertion sort often beats asymptotically faster algorithms due to low constant overhead and branch locality."),
        ("e5", "Radix sort bypasses pairwise comparisons completely by grouping integer digits across stable counting passes from least significant radix positions upward. Fixed-width machine integers or bounded keys finish in linear time proportional to key length times record count."),
    ]
    subs_indep = [_prose_sub(f, f"{f}.txt", t * 2) for f, t in indep]
    rep_indep = analyze_submissions(subs_indep)
    assert rep_indep["groups"] == []
    assert all(p["final_score"] < config.RISK_THRESHOLDS["Low"] for p in rep_indep["pairs"])

    # 5 files sharing one definition sentence stay unflagged
    shared_def = "A sorting algorithm rearranges items into ascending order according to a strict comparison predicate. "
    subs_def = [_prose_sub(f, f"{f}.txt", shared_def + t * 2) for f, t in indep]
    rep_def = analyze_submissions(subs_def)
    assert rep_def["groups"] == []
    assert all(p["final_score"] < config.THRESHOLD for p in rep_def["pairs"])

    # Template-only and short (< 60 content words) retain expected statuses
    tpl_txt = "Compare hash tables against balanced search trees regarding lookup time and memory."
    rep_tpl = analyze_submissions(
        [
            _prose_sub("tpl_only", "tpl_only.txt", tpl_txt),
            _prose_sub("short", "short.txt", "Very brief note."),
            _prose_sub("s1", "s1.txt", tpl_txt + " " + indep[0][1] * 2),
        ],
        template=_prose_sub("tpl", "template.txt", tpl_txt),
    )
    assert rep_tpl["file_statuses"]["short"] == "Not enough data"
    assert rep_tpl["groups"] == []
    assert all(p["final_score"] < config.THRESHOLD for p in rep_tpl["pairs"])


def test_prose_20000_words_fast_and_blocks_work():
    # Generate two 20,000-word prose submissions -> must complete within a few seconds
    unit_sentences = [
        f"Algorithm variant {i} processes graph nodes sequentially while storing distance estimates in arrays."
        for i in range(100)
    ]
    big_prose = " ".join(unit_sentences * 17)  # ~20,400 words
    t0 = time.perf_counter()
    rep = analyze_submissions([_prose_sub("p1", "p1.txt", big_prose), _prose_sub("p2", "p2.txt", big_prose)])
    elapsed = time.perf_counter() - t0
    assert elapsed < 5.0
    assert rep["pairs"][0]["final_score"] >= 95.0

    # Side-by-side sentence blocks still work cleanly on sample_data_text
    subs, _, _ = load_uploaded_items([
        ("t01_ali.txt", (BASE / "sample_data_text/t01_ali.txt").read_bytes()),
        ("t02_sara.docx", (BASE / "sample_data_text/t02_sara.docx").read_bytes()),
    ])
    rep_s = analyze_submissions(subs)
    assert rep_s["pairs"][0]["unit_label"] == "sentences"
    assert len(rep_s["pairs"][0]["blocks"]) >= 1
    assert rep_s["pairs"][0]["longest_block"] >= 2
