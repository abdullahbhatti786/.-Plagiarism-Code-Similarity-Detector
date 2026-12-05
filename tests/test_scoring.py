"""Unit tests for engine.scoring."""

from engine.file_loader import Submission
from engine.normalizer import normalize_all
from engine.fingerprint_index import build_fingerprint_index
from engine.scoring import score_all_pairs


def _sub(sid: str, code: str) -> Submission:
    return Submission(id=sid, filename=f"{sid}.py", raw_text=code, lines=code.splitlines())


PROG_A = '''
def compute_stats(values):
    total = 0
    count = 0
    best = values[0]
    for item in values:
        total += item
        count += 1
        if item > best:
            best = item
    avg = total / count
    return best, avg

def filter_positive(items):
    out = []
    for x in items:
        if x > 0:
            out.append(x * 2)
    return out
'''

PROG_A_RENAMED = '''
# Renamed copy with different comments
def calc_metrics(nums):
    acc = 0
    n = 0
    top = nums[0]
    for elem in nums:
        acc += elem
        n += 1
        if elem > top:
            top = elem
    mean = acc / n
    return top, mean

def keep_pos(data):
    res = []
    for val in data:
        if val > 0:
            res.append(val * 2)
    return res
'''

PROG_UNRELATED = '''
class Counter:
    def __init__(self, start):
        self.value = start

    def step(self, delta):
        while delta > 0:
            self.value = self.value + 1
            delta = delta - 1
        return self.value
'''


def test_identical_files_score_100():
    subs = [_sub("a", PROG_A), _sub("b", PROG_A)]
    nfs, _, _ = normalize_all(subs)
    idx = build_fingerprint_index(nfs)
    pairs, statuses = score_all_pairs(nfs, idx)
    assert statuses["a"] == "OK"
    assert len(pairs) == 1
    assert pairs[0].final_score >= 99.0
    assert pairs[0].risk == "High"
    assert pairs[0].num_blocks >= 1


def test_renamed_copy_scores_high_and_unrelated_scores_none():
    subs = [
        _sub("orig", PROG_A),
        _sub("copy", PROG_A_RENAMED),
        _sub("other", PROG_UNRELATED),
    ]
    nfs, _, _ = normalize_all(subs)
    idx = build_fingerprint_index(nfs)
    pairs, _ = score_all_pairs(nfs, idx)

    pair_map = {(p.file_a, p.file_b): p for p in pairs}
    copy_pair = pair_map.get(("copy", "orig")) or pair_map.get(("orig", "copy"))
    assert copy_pair is not None
    assert copy_pair.risk == "High"
    assert copy_pair.final_score >= 75.0
    assert copy_pair.longest_block >= 5

    # Unrelated file should either not appear in candidate pairs or score None
    for (fa, fb), p in pair_map.items():
        if "other" in (fa, fb):
            assert p.risk == "None"


def test_short_file_gets_not_enough_data():
    subs = [_sub("tiny", "x = 1\ny = 2\n"), _sub("normal", PROG_A)]
    nfs, _, _ = normalize_all(subs)
    idx = build_fingerprint_index(nfs)
    pairs, statuses = score_all_pairs(nfs, idx)
    assert statuses["tiny"] == "Not enough data"
    for p in pairs:
        if "tiny" in (p.file_a, p.file_b):
            assert p.risk == "Not enough data"


def test_block_merging_does_not_stretch_across_distant_b_ranges():
    from engine.scoring import extract_matching_blocks

    # Two separate matches near line 10 of A that point to line 9 vs line 65 of B
    nf_a, nf_b = normalize_all([_sub("a", PROG_A), _sub("b", PROG_A + "\n" * 45 + PROG_A)])[0]
    blocks = extract_matching_blocks([(5, 5), (6, 6), (8, 90)], nf_a, nf_b, k=7, min_block_lines=1)
    # None of the merged blocks should span 40+ lines across B
    assert all(blk.b_lines < 20 for blk in blocks)

