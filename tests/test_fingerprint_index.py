"""Unit tests for engine.fingerprint_index."""

import math
from engine.file_loader import Submission
from engine.normalizer import normalize_all
from engine.fingerprint_index import build_fingerprint_index


def _sub(sid: str, code: str) -> Submission:
    return Submission(id=sid, filename=f"{sid}.py", raw_text=code, lines=code.splitlines())


def test_common_hashes_removed_when_at_least_5_files():
    common_block = "def helper(x):\n    total = 0\n    for i in range(x):\n        total += i\n    return total\n"
    subs = [
        _sub("s1", common_block + "\na = 10\nb = a * 2\n"),
        _sub("s2", common_block + "\nc = 20\nd = c + 5\n"),
        _sub("s3", common_block + "\ne = 30\nf = e - 1\n"),
        _sub("s4", common_block + "\ng = 40\nh = g // 2\n"),
        _sub("s5", "z = 1\ny = z + 2\nprint(y)\n"),
    ]
    # 4 out of 5 files (80% > 50%) share common_block -> should be filtered out
    nfs, _, _ = normalize_all(subs)
    idx = build_fingerprint_index(nfs, k=5)
    assert idx.common_removed_count > 0
    # s1..s4 should no longer share fingerprints from common_block
    shared_w, _, positions = idx.get_shared_matches("s1", "s2")
    assert shared_w == 0.0
    assert positions == []


def test_template_hashes_removed():
    template_code = "def starter(n):\n    res = 0\n    for i in range(n):\n        res += i\n    return res\n"
    subs = [
        _sub("s1", template_code + "\nprint(starter(5))\n"),
        _sub("s2", template_code + "\nprint(starter(9))\n"),
    ]
    nfs, tpl_nf, _ = normalize_all(subs, template=_sub("template", template_code))
    idx = build_fingerprint_index(nfs, template_file=tpl_nf, k=5)
    assert idx.template_removed_count > 0


def test_rarity_weight_formula_and_position_cap():
    repeated = "x = x + 1\n" * 12
    subs = [
        _sub("s1", repeated),
        _sub("s2", repeated),
        _sub("s3", "a = 10\nb = 20\nc = a + b\n"),
        _sub("s4", "m = 1\nn = 2\np = m * n\n"),
        _sub("s5", "u = 5\nv = 6\nw = u - v\n"),
    ]
    nfs, _, _ = normalize_all(subs)
    idx = build_fingerprint_index(nfs, k=5, max_positions_per_hash=5)
    # Every position list in the index must be capped at 5
    for file_map in idx.index.values():
        for pos_list in file_map.values():
            assert len(pos_list) <= 5
    # Verify weight formula 1 + ln(N/df) for df=2, N=5
    for h, df_val in idx.df.items():
        assert math.isclose(idx.get_weight(h), 1.0 + math.log(5 / df_val), rel_tol=1e-9)


def test_3_copies_plus_4_independent_gives_normal_group_no_mass_alert():
    from engine.report import analyze_submissions
    from sample_data.generate_samples import S01_ALI, S02_SARA, S04_AYESHA, S05_BILAL, S06_NOOR, S11_HIRA

    subs = [
        _sub("c1", S01_ALI),
        _sub("c2", S02_SARA),
        _sub("c3", S01_ALI.replace("largest", "top_val")),
        _sub("i1", S04_AYESHA),
        _sub("i2", S05_BILAL),
        _sub("i3", S06_NOOR),
        _sub("i4", S11_HIRA),
    ]
    report = analyze_submissions(subs)
    assert report["mass_similarity_alerts"] == []
    group_sets = [set(g["members"]) for g in report["groups"]]
    assert {"c1", "c2", "c3"} in group_sets


def test_6_copies_plus_4_independent_gives_no_group_and_mass_alert():
    from engine.report import analyze_submissions
    from sample_data.generate_samples import MASS_COPY_FILES

    subs = [_sub(name[:-3], code) for name, code in sorted(MASS_COPY_FILES.items())]
    report = analyze_submissions(subs)
    assert report["groups"] == []
    alerts = report["mass_similarity_alerts"]
    assert len(alerts) == 1
    assert alerts[0]["count"] == 6
    assert set(alerts[0]["files"]) == {
        "m01_copy1",
        "m02_copy2",
        "m03_copy3",
        "m04_copy4",
        "m05_copy5",
        "m06_copy6",
    }
    assert "6 files are nearly identical" in alerts[0]["message"]
    assert "60%" in alerts[0]["message"]
