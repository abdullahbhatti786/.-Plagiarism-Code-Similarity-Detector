"""Unit tests for engine.rabin_karp."""

import random
import config
from engine.rabin_karp import rabin_karp_search, rolling_kgram_hashes


def _naive_search(pattern: str, text: str) -> list[int]:
    """Reference brute-force search used to verify Rabin-Karp."""
    m = len(pattern)
    if m == 0 or m > len(text):
        return []
    return [i for i in range(len(text) - m + 1) if text[i : i + m] == pattern]


def test_rabin_karp_matches_naive_on_200_random_strings():
    rng = random.Random(42)
    alphabet = "abcd"
    for _ in range(200):
        text_len = rng.randint(5, 80)
        pat_len = rng.randint(1, 10)
        text = "".join(rng.choice(alphabet) for _ in range(text_len))
        # Mix embedded patterns and completely random patterns
        if rng.random() < 0.6 and text_len >= pat_len:
            start = rng.randint(0, text_len - pat_len)
            pattern = text[start : start + pat_len]
        else:
            pattern = "".join(rng.choice(alphabet) for _ in range(pat_len))
        assert rabin_karp_search(pattern, text) == _naive_search(pattern, text)


def test_rabin_karp_handles_forced_collisions():
    # Small modulus = 5 forces frequent hash collisions; verification must still match naive
    text = "abcdefghijabcdef"
    pattern = "abcdef"
    assert rabin_karp_search(pattern, text, base=256, modulus=5) == [0, 10]


def test_rolling_hash_equals_recomputed_hash_for_every_window():
    rng = random.Random(123)
    tokens = [rng.randint(1, 500) for _ in range(120)]
    k = 7
    rolled = rolling_kgram_hashes(tokens, k=k)
    assert len(rolled) == len(tokens) - k + 1

    for h, start in rolled:
        recomputed = 0
        for tok in tokens[start : start + k]:
            recomputed = (recomputed * config.BASE + tok) % config.MODULUS
        assert h == recomputed


def test_rolling_kgram_short_input_returns_empty():
    assert rolling_kgram_hashes([1, 2, 3], k=7) == []
