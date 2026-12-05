"""Longest Common Subsequence (LCS) using Dynamic Programming.

Measures how much of one normalized program appears in another in the same
order, even when a student has inserted extra filler lines between copied lines.
"""

from __future__ import annotations

from typing import Sequence, TypeVar

T = TypeVar("T")


def lcs_length(seq_a: Sequence[T], seq_b: Sequence[T]) -> int:
    """Compute the length of the Longest Common Subsequence using two DP rows.

    Why: A full (n + 1) x (m + 1) DP matrix uses O(n * m) memory. Since each row
    only depends on the previous row, keeping just two rows reduces memory to
    O(min(n, m)) while producing the exact same LCS length.
    Time complexity: O(n * m) where n = len(seq_a) and m = len(seq_b).
    Space complexity: O(min(n, m)).
    """
    if not seq_a or not seq_b:
        return 0

    # Keep seq_b as the shorter sequence so the DP rows use minimal memory
    if len(seq_a) < len(seq_b):
        seq_a, seq_b = seq_b, seq_a

    m = len(seq_b)
    prev_row = [0] * (m + 1)
    curr_row = [0] * (m + 1)

    for item_a in seq_a:
        for j in range(1, m + 1):
            if item_a == seq_b[j - 1]:
                curr_row[j] = prev_row[j - 1] + 1
            else:
                # Take the better subsequence obtained by skipping either item
                curr_row[j] = prev_row[j] if prev_row[j] >= curr_row[j - 1] else curr_row[j - 1]
        # Swap row references in O(1) instead of allocating a new list each iteration
        prev_row, curr_row = curr_row, prev_row

    return prev_row[m]


def lcs_backtrack(seq_a: Sequence[T], seq_b: Sequence[T]) -> list[tuple[int, int]]:
    """Compute matched (index_a, index_b) pairs along an LCS using full DP table.

    Why: Useful for small inputs when we want the actual aligned positions, not
    just the scalar LCS length.
    Time complexity: O(n * m) where n = len(seq_a) and m = len(seq_b).
    Space complexity: O(n * m) for the DP table.
    """
    n = len(seq_a)
    m = len(seq_b)
    if n == 0 or m == 0:
        return []

    # Build full (n + 1) x (m + 1) DP table
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        item_a = seq_a[i - 1]
        for j in range(1, m + 1):
            if item_a == seq_b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = dp[i - 1][j] if dp[i - 1][j] >= dp[i][j - 1] else dp[i][j - 1]

    # Walk backwards from (n, m) to (0, 0) to reconstruct matched index pairs
    matches: list[tuple[int, int]] = []
    i, j = n, m
    while i > 0 and j > 0:
        if seq_a[i - 1] == seq_b[j - 1]:
            matches.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1

    matches.reverse()
    return matches
