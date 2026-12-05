"""Rabin-Karp rolling hash implementation written by hand.

Provides both:
1. Textbook `rabin_karp_search(pattern, text)` for exact pattern search.
2. `rolling_kgram_hashes(token_ints, k)` for O(n) code fingerprinting across all
   consecutive k-token windows in a normalized submission.
"""

from __future__ import annotations

from typing import Sequence

import config


def _to_int_sequence(seq: Sequence[int] | str) -> list[int]:
    """Convert a string or integer sequence into a uniform list of integers.

    Why: Allows `rabin_karp_search` to work identically on Python strings (via ord)
    and integer token streams.
    Time complexity: O(N) where N is the length of seq.
    """
    if isinstance(seq, str):
        return [ord(ch) for ch in seq]
    return list(seq)


def rabin_karp_search(
    pattern: Sequence[int] | str,
    text: Sequence[int] | str,
    base: int = config.BASE,
    modulus: int = config.MODULUS,
) -> list[int]:
    """Find all start indices where `pattern` occurs inside `text` via Rabin-Karp.

    Why: Demonstrates the classic O(n + m) average-case rolling hash string-search
    algorithm with explicit collision verification.
    Time complexity: O(n + m) average case, O(n * m) worst case if every window collides,
    where n = len(text) and m = len(pattern).
    """
    m = len(pattern)
    n = len(text)
    if m == 0 or m > n:
        return []

    pat_vals = _to_int_sequence(pattern)
    txt_vals = _to_int_sequence(text)

    # Precompute high_power = (base ** (m - 1)) % modulus for removing the leftmost item
    high_power = pow(base, m - 1, modulus)

    pat_hash = 0
    win_hash = 0
    for i in range(m):
        pat_hash = (pat_hash * base + pat_vals[i]) % modulus
        win_hash = (win_hash * base + txt_vals[i]) % modulus

    matches: list[int] = []
    for start in range(n - m + 1):
        # Only compare actual elements when the hashes match (guards against collisions)
        if win_hash == pat_hash and txt_vals[start : start + m] == pat_vals:
            matches.append(start)

        # Roll the hash one step right: drop txt_vals[start], add txt_vals[start + m]
        if start + m < n:
            removed = (txt_vals[start] * high_power) % modulus
            win_hash = ((win_hash - removed) * base + txt_vals[start + m]) % modulus

    return matches


def rolling_kgram_hashes(
    token_ints: Sequence[int],
    k: int = config.K,
    base: int = config.BASE,
    modulus: int = config.MODULUS,
) -> list[tuple[int, int]]:
    """Compute (hash_value, start_index) for every k-token window in O(n) time.

    Why: Hashing each k-gram from scratch costs O(n * k). A rolling hash updates
    in O(1) per step using:

        new_hash = ((old_hash - first * BASE^(k - 1)) * BASE + new) mod MODULUS

    Worked numeric example (k = 3, BASE = 10, MODULUS = 97, tokens = [2, 5, 3, 7]):
      - high_power = 10^(3 - 1) mod 97 = 100 mod 97 = 3
      - Window 0 ([2, 5, 3]):
          old_hash = (2 * 100 + 5 * 10 + 3) mod 97 = 253 mod 97 = 59
          Emit (59, 0)
      - Slide to Window 1 ([5, 3, 7]), dropping first=2 and adding new=7:
          new_hash = ((59 - 2 * 3) * 10 + 7) mod 97
                   = (53 * 10 + 7) mod 97
                   = 537 mod 97 = 52
          Check directly: (5 * 100 + 3 * 10 + 7) mod 97 = 537 mod 97 = 52!
          Emit (52, 1)

    Time complexity: O(n) where n = len(token_ints).
    """
    n = len(token_ints)
    if k <= 0 or n < k:
        return []

    # high_power = BASE^(k - 1) mod MODULUS
    high_power = pow(base, k - 1, modulus)

    # Compute the hash of the initial window token_ints[0 : k]
    current_hash = 0
    for i in range(k):
        current_hash = (current_hash * base + token_ints[i]) % modulus

    results: list[tuple[int, int]] = [(current_hash, 0)]

    # Slide the window across the remaining tokens in O(1) per position
    for start in range(1, n - k + 1):
        first_tok = token_ints[start - 1]
        new_tok = token_ints[start + k - 1]
        removed = (first_tok * high_power) % modulus
        current_hash = ((current_hash - removed) * base + new_tok) % modulus
        results.append((current_hash, start))

    return results
