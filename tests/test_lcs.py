"""Unit tests for engine.lcs."""

from engine.lcs import lcs_backtrack, lcs_length


def test_known_lcs_example():
    assert lcs_length("ABCBDAB", "BDCABA") == 4


def test_lcs_backtrack_matches_length_and_order():
    a = "ABCBDAB"
    b = "BDCABA"
    pairs = lcs_backtrack(a, b)
    assert len(pairs) == 4
    # Indices must be strictly increasing and characters must match
    for idx in range(len(pairs)):
        ia, ib = pairs[idx]
        assert a[ia] == b[ib]
        if idx > 0:
            assert ia > pairs[idx - 1][0]
            assert ib > pairs[idx - 1][1]


def test_lcs_edge_cases():
    assert lcs_length([], [1, 2, 3]) == 0
    assert lcs_length([1, 2, 3], []) == 0
    assert lcs_length([10, 20, 30], [10, 20, 30]) == 3
    assert lcs_length([1, 2, 3], [4, 5, 6]) == 0
