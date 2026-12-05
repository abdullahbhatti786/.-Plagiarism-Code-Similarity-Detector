"""Pairwise similarity scoring, matching-block extraction, and evidence notes.

Combines weighted Rabin-Karp fingerprint overlap with memory-optimized LCS
similarity, extracts contiguous matching code blocks mapped back to original
line numbers, and attaches plain-English reasons why each pair was flagged.
"""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Optional

import config
from engine.fingerprint_index import FingerprintIndex
from engine.lcs import lcs_length
from engine.normalizer import CleanedLine, NormalizedFile
from engine.rabin_karp import rolling_kgram_hashes


@dataclass
class MatchingBlock:
    """A contiguous matched code region mapped to original 1-based line numbers.

    Why: Powers the side-by-side highlighted viewer and longest-block metrics.
    Time complexity: O(1) construction.
    """

    a_start: int
    a_end: int
    b_start: int
    b_end: int
    unit: str = "line"

    @property
    def a_lines(self) -> int:
        """Return the number of matched lines in submission A (O(1))."""
        return self.a_end - self.a_start + 1

    @property
    def b_lines(self) -> int:
        """Return the number of matched lines in submission B (O(1))."""
        return self.b_end - self.b_start + 1

    @property
    def line_count(self) -> int:
        """Return the span length using the larger side's line count (O(1))."""
        return max(self.a_lines, self.b_lines)

    def to_dict(self) -> dict:
        """Serialize this matching block to a JSON-compatible dictionary (O(1))."""
        data = {
            "a_start": self.a_start,
            "a_end": self.a_end,
            "b_start": self.b_start,
            "b_end": self.b_end,
            "a_lines": self.a_lines,
            "b_lines": self.b_lines,
        }
        if self.unit != "line":
            data["unit"] = self.unit
        return data


@dataclass
class PairResult:
    """Complete similarity evidence for a pair of student submissions.

    Why: Provides ranked tables, detail pages, graphs, and CSV exports with
    consistent metrics and plain-English explanations.
    Time complexity: O(1) construction.
    """

    file_a: str
    file_b: str
    fingerprint_score: float  # 0..100 percentage
    lcs_score: float          # 0..100 percentage
    final_score: float        # 0..100 weighted percentage
    risk: str                 # "High", "Medium", "Low", "None", or "Not enough data"
    longest_block: int
    num_blocks: int
    rare_shared: int
    blocks: list[MatchingBlock] = field(default_factory=list)
    why_flagged: list[str] = field(default_factory=list)
    lcs_skipped: bool = False
    containment_score: Optional[float] = None

    def to_dict(self) -> dict:
        """Serialize PairResult to a JSON-compatible dictionary.

        Why: Used by report persistence, Flask JSON API, and templates.
        Time complexity: O(B) where B is the number of matching blocks.
        """
        data = {
            "file_a": self.file_a,
            "file_b": self.file_b,
            "fingerprint_score": self.fingerprint_score,
            "lcs_score": self.lcs_score,
            "final_score": self.final_score,
            "risk": self.risk,
            "longest_block": self.longest_block,
            "num_blocks": self.num_blocks,
            "rare_shared": self.rare_shared,
            "blocks": [b.to_dict() for b in self.blocks],
            "why_flagged": list(self.why_flagged),
            "lcs_skipped": self.lcs_skipped,
        }
        if self.containment_score is not None:
            data["containment_score"] = self.containment_score
        return data


def extract_matching_blocks(
    matched_positions: list[tuple[int, int]],
    file_a: NormalizedFile,
    file_b: NormalizedFile,
    k: int = config.K,
    min_block_lines: int = config.MIN_BLOCK_LINES,
) -> list[MatchingBlock]:
    """Group k-gram matches into merged original-line blocks.

    Steps:
      1. Group (posA, posB) matches by diagonal d = posA - posB.
      2. Merge consecutive or overlapping k-grams along each diagonal into token spans.
      3. Convert each token span to original 1-based line ranges (ignoring trailing DEDENT).
      4. Merge overlapping or directly adjacent line blocks.
      5. Drop blocks shorter than min_block_lines.

    Why: Single k-gram hits are noisy; instructors need clean line-level blocks
    they can inspect side by side.
    Time complexity: O(M log M + M * k) where M is the number of matched k-grams.
    """
    if not matched_positions:
        return []

    # Step 1: Group matches by diagonal (posA - posB constant)
    diagonals: dict[int, list[tuple[int, int]]] = {}
    for pa, pb in matched_positions:
        diagonals.setdefault(pa - pb, []).append((pa, pb))

    raw_blocks: list[MatchingBlock] = []
    tokens_a = file_a.tokens
    tokens_b = file_b.tokens

    for diag_pairs in diagonals.values():
        diag_pairs.sort()
        # Start the first diagonal run
        run_a_start, run_b_start = diag_pairs[0]
        run_a_end = run_a_start + k - 1
        run_b_end = run_b_start + k - 1

        runs: list[tuple[int, int, int, int]] = []
        for pa, pb in diag_pairs[1:]:
            # Consecutive or overlapping along the same diagonal
            if pa <= run_a_end + 1 and pb <= run_b_end + 1:
                run_a_end = max(run_a_end, pa + k - 1)
                run_b_end = max(run_b_end, pb + k - 1)
            else:
                runs.append((run_a_start, run_a_end, run_b_start, run_b_end))
                run_a_start, run_b_start = pa, pb
                run_a_end = pa + k - 1
                run_b_end = pb + k - 1
        runs.append((run_a_start, run_a_end, run_b_start, run_b_end))

        # Step 3: Map each token run to original line ranges
        for a_s, a_e, b_s, b_e in runs:
            lines_a = [
                tokens_a[i].line
                for i in range(a_s, min(a_e + 1, len(tokens_a)))
                if tokens_a[i].text != "DEDENT"
            ] or [tokens_a[i].line for i in range(a_s, min(a_e + 1, len(tokens_a)))]

            lines_b = [
                tokens_b[i].line
                for i in range(b_s, min(b_e + 1, len(tokens_b)))
                if tokens_b[i].text != "DEDENT"
            ] or [tokens_b[i].line for i in range(b_s, min(b_e + 1, len(tokens_b)))]

            if lines_a and lines_b:
                raw_blocks.append(
                    MatchingBlock(
                        a_start=min(lines_a),
                        a_end=max(lines_a),
                        b_start=min(lines_b),
                        b_end=max(lines_b),
                    )
                )

    if not raw_blocks:
        return []

    # Step 4: Merge overlapping or adjacent line blocks in BOTH A and B intervals
    raw_blocks.sort(key=lambda b: (b.a_start, b.b_start, b.a_end, b.b_end))
    merged: list[MatchingBlock] = []
    for blk in raw_blocks:
        placed = False
        for idx, prev in enumerate(merged):
            a_overlaps = blk.a_start <= prev.a_end + 1 and prev.a_start <= blk.a_end + 1
            b_overlaps = blk.b_start <= prev.b_end + 1 and prev.b_start <= blk.b_end + 1
            if a_overlaps and b_overlaps:
                merged[idx] = MatchingBlock(
                    a_start=min(prev.a_start, blk.a_start),
                    a_end=max(prev.a_end, blk.a_end),
                    b_start=min(prev.b_start, blk.b_start),
                    b_end=max(prev.b_end, blk.b_end),
                )
                placed = True
                break
        if not placed:
            merged.append(blk)

    # Step 5: Filter out tiny matches below MIN_BLOCK_LINES
    return [b for b in merged if b.a_lines >= min_block_lines and b.b_lines >= min_block_lines]


def _merge_blocks_with_gap(blocks: list[MatchingBlock], max_gap: int, unit: str) -> list[MatchingBlock]:
    """Merge matching blocks whose intervals overlap or are within max_gap on both sides.

    Why: Single-sentence filler or minor edits should not fragment an otherwise
    contiguous copied passage into disconnected micro-blocks.
    Time complexity: O(B^2) worst-case where B is raw blocks, typically O(B log B).
    """
    if not blocks:
        return []
    blocks.sort(key=lambda b: (b.a_start, b.b_start, b.a_end, b.b_end))
    merged: list[MatchingBlock] = []
    for blk in blocks:
        placed = False
        for idx, prev in enumerate(merged):
            a_close = blk.a_start <= prev.a_end + max_gap + 1 and prev.a_start <= blk.a_end + max_gap + 1
            b_close = blk.b_start <= prev.b_end + max_gap + 1 and prev.b_start <= blk.b_end + max_gap + 1
            if a_close and b_close:
                merged[idx] = MatchingBlock(
                    a_start=min(prev.a_start, blk.a_start),
                    a_end=max(prev.a_end, blk.a_end),
                    b_start=min(prev.b_start, blk.b_start),
                    b_end=max(prev.b_end, blk.b_end),
                    unit=unit,
                )
                placed = True
                break
        if not placed:
            merged.append(
                MatchingBlock(
                    a_start=blk.a_start,
                    a_end=blk.a_end,
                    b_start=blk.b_start,
                    b_end=blk.b_end,
                    unit=unit,
                )
            )
    return merged


def _shared_chunk_spans(
    tokens_a: list,
    tokens_b: list,
    chunk_size: int = config.PROSE_CONTAINMENT_CHUNK,
) -> list[tuple[int, int, int]]:
    """Find matching (pos_a, pos_b, chunk_size) spans for shared normalized word chunks.

    Why: Captures sentence/phrase evidence even when synonym swaps or filler break
    longer k-gram runs in prose submissions.
    Time complexity: O(Na + Nb) average using a hash map of B's chunks.
    """
    if len(tokens_a) < chunk_size or len(tokens_b) < chunk_size:
        return []
    b_index: dict[tuple[str, ...], list[int]] = {}
    for pb in range(len(tokens_b) - chunk_size + 1):
        key = tuple(tokens_b[pb + j].text for j in range(chunk_size))
        locs = b_index.setdefault(key, [])
        if len(locs) < 4:
            locs.append(pb)

    spans: list[tuple[int, int, int]] = []
    for pa in range(len(tokens_a) - chunk_size + 1):
        key = tuple(tokens_a[pa + j].text for j in range(chunk_size))
        for pb in b_index.get(key, ()):
            spans.append((pa, pb, chunk_size))
    return spans


def extract_text_matching_blocks(
    matched_positions: list[tuple[int, int]],
    file_a: NormalizedFile,
    file_b: NormalizedFile,
    k: int = config.TEXT_K,
) -> list[MatchingBlock]:
    """Build sentence-level or word-level evidence blocks for prose pairs.

    Why: Punctuation removal (e.g., replacing periods with commas), shuffled
    sentences, and interleaved filler sentences defeat code-line block extraction;
    this maps k-gram and 3-word chunk evidence back to sentences or word spans.
    Time complexity: O(Na + Nb + M log M) where Na, Nb are token counts and M is matches.
    """
    tokens_a = file_a.tokens
    tokens_b = file_b.tokens
    if not tokens_a or not tokens_b:
        return []

    max_line_a = max(t.line for t in tokens_a)
    max_line_b = max(t.line for t in tokens_b)
    single_sentence_mode = max_line_a <= 1 or max_line_b <= 1

    spans: list[tuple[int, int, int]] = [(pa, pb, k) for pa, pb in matched_positions]
    spans.extend(_shared_chunk_spans(tokens_a, tokens_b))
    if not spans:
        return []

    if single_sentence_mode:
        # Word-range blocks (1-based normalized token indices) for unpunctuated text
        raw_word_blocks: list[MatchingBlock] = []
        for pa, pb, span_len in spans:
            a_end = min(len(tokens_a), pa + span_len)
            b_end = min(len(tokens_b), pb + span_len)
            raw_word_blocks.append(
                MatchingBlock(
                    a_start=pa + 1,
                    a_end=a_end,
                    b_start=pb + 1,
                    b_end=b_end,
                    unit="word",
                )
            )
        return _merge_blocks_with_gap(raw_word_blocks, max_gap=4, unit="word")

    # Multi-sentence prose: map matches to 1-based sentence numbers and allow 1-sentence filler gap
    raw_sent_blocks: list[MatchingBlock] = []
    for pa, pb, span_len in spans:
        a_lines = [tokens_a[i].line for i in range(pa, min(pa + span_len, len(tokens_a)))]
        b_lines = [tokens_b[i].line for i in range(pb, min(pb + span_len, len(tokens_b)))]
        if a_lines and b_lines:
            raw_sent_blocks.append(
                MatchingBlock(
                    a_start=min(a_lines),
                    a_end=max(a_lines),
                    b_start=min(b_lines),
                    b_end=max(b_lines),
                    unit="line",
                )
            )
    return _merge_blocks_with_gap(raw_sent_blocks, max_gap=1, unit="line")


def _filter_template_lines(
    cleaned_lines: list[CleanedLine],
    template_line_counts: Optional[Counter[int]],
) -> list[int]:
    """Return cleaned-line hashes while subtracting starter/template lines.

    Why: Prevents starter code lines from artificially inflating LCS similarity
    between two honest students who used the same instructor template.
    Time complexity: O(L) where L is the number of cleaned lines.
    """
    if not template_line_counts:
        return [cl.line_hash for cl in cleaned_lines]

    remaining = Counter(template_line_counts)
    filtered_hashes: list[int] = []
    for cl in cleaned_lines:
        # Only strip lines with >= 2 tokens that match an unused template line
        if remaining.get(cl.line_hash, 0) > 0 and len(cl.text.split()) >= 2:
            remaining[cl.line_hash] -= 1
        else:
            filtered_hashes.append(cl.line_hash)
    return filtered_hashes


def _winnow_hashes(hashes: list[int], window: int) -> list[int]:
    """Select content-based minimum hashes per sliding window (winnowing).

    Why: Makes ordered prose LCS independent of sentence punctuation while keeping
    anchor alignment intact after insertions and bounding length on long docs.
    Time complexity: O(N) over N hashes using a monotonic deque.
    """
    n = len(hashes)
    if n == 0:
        return []
    if window <= 1 or n <= window:
        return list(hashes)

    dq: deque[int] = deque()
    selected: list[int] = []
    last_chosen_idx = -1

    for idx, val in enumerate(hashes):
        while dq and hashes[dq[-1]] >= val:
            dq.pop()
        dq.append(idx)
        if dq[0] <= idx - window:
            dq.popleft()
        if idx >= window - 1:
            best_idx = dq[0]
            if best_idx != last_chosen_idx:
                selected.append(hashes[best_idx])
                last_chosen_idx = best_idx
    return selected


def _build_prose_order_anchors(
    normalized_files: list[NormalizedFile],
    index: FingerprintIndex,
    template_file: Optional[NormalizedFile],
) -> dict[str, list[int]]:
    """Build punctuation-independent ordered winnowed hash sequences for prose files.

    Why: Derives LCS sequences directly from surviving non-template, non-common
    word k-grams rather than punctuation-dependent sentence lines.
    Time complexity: O(T) across total prose tokens T.
    """
    k = index.k
    template_grams: set[tuple[int, ...]] = set()
    if template_file is not None and len(template_file.token_ints) >= k:
        for p in range(len(template_file.token_ints) - k + 1):
            template_grams.add(tuple(template_file.token_ints[p : p + k]))

    anchors: dict[str, list[int]] = {}
    for nf in normalized_files:
        fid = nf.file_id
        toks = nf.token_ints
        if len(toks) < k:
            anchors[fid] = []
            continue

        surviving: list[int] = []
        for fp_hash, pos in rolling_kgram_hashes(toks, k):
            if fp_hash not in index.index:
                continue
            if template_grams and tuple(toks[pos : pos + k]) in template_grams:
                continue
            surviving.append(fp_hash)

        # Adapt window on very long texts so LCS remains well within sub-second cost
        win = max(
            config.PROSE_WINNOW_WINDOW,
            (2 * len(surviving)) // max(1, config.PROSE_MAX_LCS_ITEMS),
        )
        anchors[fid] = _winnow_hashes(surviving, win)
    return anchors


def _build_prose_containment_sets(
    normalized_files: list[NormalizedFile],
    template_file: Optional[NormalizedFile],
    min_tokens: int,
) -> tuple[dict[str, set[tuple[int, ...]]], dict[str, set[int]]]:
    """Build template- and common-filtered normalized chunk and sentence sets for prose.

    Why: Powers order-independent chunk containment so sentence shuffling cannot
    hide copied prose, while still ignoring starter templates and common phrases.
    Time complexity: O(T) across total prose tokens T.
    """
    chunk_k = config.PROSE_CONTAINMENT_CHUNK
    tpl_chunks: set[tuple[int, ...]] = set()
    tpl_sents: set[int] = set()
    if template_file is not None:
        t_toks = template_file.token_ints
        for i in range(max(0, len(t_toks) - chunk_k + 1)):
            tpl_chunks.add(tuple(t_toks[i : i + chunk_k]))
        for cl in template_file.cleaned_lines:
            if len(cl.text.split()) >= 2:
                tpl_sents.add(cl.line_hash)

    eligible_files = [nf for nf in normalized_files if len(nf.tokens) >= min_tokens]
    eligible_count = len(eligible_files)
    use_common_filter = eligible_count >= config.COMMON_FILTER_MIN_FILES

    raw_chunks_by_id: dict[str, set[tuple[int, ...]]] = {}
    raw_sents_by_id: dict[str, set[int]] = {}
    chunk_df: Counter[tuple[int, ...]] = Counter()
    sent_df: Counter[int] = Counter()

    for nf in normalized_files:
        toks = nf.token_ints
        cset = {
            tuple(toks[i : i + chunk_k])
            for i in range(max(0, len(toks) - chunk_k + 1))
        } - tpl_chunks
        sset = {
            cl.line_hash
            for cl in nf.cleaned_lines
            if len(cl.text.split()) >= 2
        } - tpl_sents
        raw_chunks_by_id[nf.file_id] = cset
        raw_sents_by_id[nf.file_id] = sset
        if len(nf.tokens) >= min_tokens:
            chunk_df.update(cset)
            sent_df.update(sset)

    if not use_common_filter:
        return raw_chunks_by_id, raw_sents_by_id

    common_chunks = {c for c, df in chunk_df.items() if (df / eligible_count) > config.COMMON_RATIO}
    common_sents = {s for s, df in sent_df.items() if (df / eligible_count) > config.COMMON_RATIO}
    return (
        {fid: cset - common_chunks for fid, cset in raw_chunks_by_id.items()},
        {fid: sset - common_sents for fid, sset in raw_sents_by_id.items()},
    )


def _build_why_flagged(
    fp_pct: float,
    lcs_pct: float,
    final_pct: float,
    longest_block: int,
    num_blocks: int,
    rare_shared: int,
    num_files: int,
    lcs_skipped: bool,
    containment_pct: Optional[float] = None,
) -> list[str]:
    """Generate clear, non-accusatory plain-English evidence statements.

    Why: Helps the instructor understand *why* a pair received its score rather
    than showing a single opaque percentage.
    Time complexity: O(1).
    """
    reasons: list[str] = []
    reasons.append(
        f"Fingerprint overlap is {fp_pct:.1f}% after filtering starter and common class code."
    )
    if containment_pct is not None:
        reasons.append(
            f"Normalized chunk containment is {containment_pct:.1f}% regardless of sentence order."
        )
    if not lcs_skipped:
        unit_desc = "winnowed word chunks" if containment_pct is not None else "normalized lines"
        reasons.append(
            f"Ordered sequence match (LCS) is {lcs_pct:.1f}% across {unit_desc}."
        )
    else:
        reasons.append(
            "Ordered LCS comparison was skipped because fingerprint overlap fell below the prefilter."
        )
    if num_blocks > 0:
        unit_word = "sentences" if containment_pct is not None else "lines"
        reasons.append(
            f"Found {num_blocks} matching block(s), with the longest spanning {longest_block} {unit_word}."
        )
    if rare_shared > 0:
        reasons.append(
            f"Shares {rare_shared} rare k-gram fingerprint(s) seen in at most {config.RARE_DF_MAX} of {num_files} submissions."
        )
    if final_pct < config.RISK_THRESHOLDS["Low"]:
        reasons.append("Overall overlap is low and likely reflects coincidental structure.")
    return reasons


def score_all_pairs(
    normalized_files: list[NormalizedFile],
    index: FingerprintIndex,
    template_file: Optional[NormalizedFile] = None,
    prefilter: float = config.PREFILTER,
    weight_hash: float = config.WEIGHT_HASH,
    weight_lcs: float = config.WEIGHT_LCS,
    min_tokens: int = config.MIN_TOKENS,
    min_block_lines: int = config.MIN_BLOCK_LINES,
    kind: str = "code",
) -> tuple[list[PairResult], dict[str, str]]:
    """Score candidate pairs discovered by the inverted index.

    Why: Uses the index to avoid blind all-pairs comparisons, applies prefiltering
    before running O(n * m) LCS, and marks tiny submissions as 'Not enough data'.
    Time complexity: O(C * (U + n * m)) where C is candidate pairs from the index.
    """
    files_by_id = {nf.file_id: nf for nf in normalized_files}
    is_prose = (kind == "prose") or any(nf.mode == "prose" for nf in normalized_files)

    # Determine per-file eligibility before scoring
    file_statuses: dict[str, str] = {}
    for nf in normalized_files:
        if len(nf.tokens) < min_tokens:
            file_statuses[nf.file_id] = "Not enough data"
        else:
            file_statuses[nf.file_id] = "OK"

    if is_prose:
        prose_anchors = _build_prose_order_anchors(normalized_files, index, template_file)
        prose_chunks, prose_sents = _build_prose_containment_sets(
            normalized_files, template_file, min_tokens
        )
        line_hashes_by_id = prose_anchors
    else:
        template_line_counts: Optional[Counter[int]] = None
        if template_file is not None:
            template_line_counts = Counter(
                cl.line_hash for cl in template_file.cleaned_lines if len(cl.text.split()) >= 2
            )

        line_hashes_by_id = {
            nf.file_id: _filter_template_lines(nf.cleaned_lines, template_line_counts)
            for nf in normalized_files
        }

    results: list[PairResult] = []
    for fid_a, fid_b in index.candidate_pairs():
        nf_a = files_by_id[fid_a]
        nf_b = files_by_id[fid_b]

        # Never flag files with fewer than MIN_TOKENS cleaned tokens
        if file_statuses[fid_a] != "OK" or file_statuses[fid_b] != "OK":
            results.append(
                PairResult(
                    file_a=fid_a,
                    file_b=fid_b,
                    fingerprint_score=0.0,
                    lcs_score=0.0,
                    final_score=0.0,
                    risk="Not enough data",
                    longest_block=0,
                    num_blocks=0,
                    rare_shared=0,
                    blocks=[],
                    why_flagged=[
                        f"At least one submission has fewer than {min_tokens} normalized tokens (Not enough data)."
                    ],
                    lcs_skipped=True,
                    containment_score=0.0 if is_prose else None,
                )
            )
            continue

        shared_weight, rare_shared, matched_positions = index.get_shared_matches(fid_a, fid_b)
        if not matched_positions or shared_weight <= 0.0:
            continue

        min_weight = min(
            index.file_total_weights.get(fid_a, 0.0),
            index.file_total_weights.get(fid_b, 0.0),
        )
        fp_ratio = min(1.0, shared_weight / min_weight) if min_weight > 0.0 else 0.0

        # Prefilter: skip expensive LCS if fingerprint overlap is negligible
        if fp_ratio < prefilter:
            lcs_ratio = 0.0
            contain_ratio = 0.0
            lcs_skipped = True
        else:
            hashes_a = line_hashes_by_id[fid_a]
            hashes_b = line_hashes_by_id[fid_b]
            min_lines = min(len(hashes_a), len(hashes_b))
            if min_lines > 0:
                common_len = lcs_length(hashes_a, hashes_b)
                lcs_ratio = min(1.0, common_len / min_lines)
            else:
                lcs_ratio = 0.0

            if is_prose:
                ca, cb = prose_chunks[fid_a], prose_chunks[fid_b]
                word_contain = (len(ca & cb) / min(len(ca), len(cb))) if min(len(ca), len(cb)) > 0 else 0.0
                sa, sb = prose_sents[fid_a], prose_sents[fid_b]
                sent_contain = (len(sa & sb) / min(len(sa), len(sb))) if min(len(sa), len(sb)) >= 2 else 0.0
                contain_ratio = min(1.0, max(word_contain, sent_contain))
            else:
                contain_ratio = 0.0
            lcs_skipped = False

        if is_prose:
            final_score = round(
                min(
                    100.0,
                    max(
                        0.0,
                        100.0
                        * (
                            config.PROSE_WEIGHT_HASH * fp_ratio
                            + config.PROSE_WEIGHT_LCS * lcs_ratio
                            + config.PROSE_WEIGHT_CONTAIN * contain_ratio
                        ),
                    ),
                ),
                1,
            )
            containment_pct: Optional[float] = round(contain_ratio * 100.0, 1)
        else:
            final_score = round(
                min(100.0, max(0.0, 100.0 * (weight_hash * fp_ratio + weight_lcs * lcs_ratio))),
                1,
            )
            containment_pct = None
        fp_pct = round(fp_ratio * 100.0, 1)
        lcs_pct = round(lcs_ratio * 100.0, 1)

        if is_prose:
            blocks = extract_text_matching_blocks(
                matched_positions,
                nf_a,
                nf_b,
                k=index.k,
            )
        else:
            blocks = extract_matching_blocks(
                matched_positions,
                nf_a,
                nf_b,
                k=index.k,
                min_block_lines=min_block_lines,
            )
        longest_block = max((b.line_count for b in blocks), default=0)
        risk = config.get_risk_level(final_score)
        reasons = _build_why_flagged(
            fp_pct=fp_pct,
            lcs_pct=lcs_pct,
            final_pct=final_score,
            longest_block=longest_block,
            num_blocks=len(blocks),
            rare_shared=rare_shared,
            num_files=index.num_files,
            lcs_skipped=lcs_skipped,
            containment_pct=containment_pct,
        )

        results.append(
            PairResult(
                file_a=fid_a,
                file_b=fid_b,
                fingerprint_score=fp_pct,
                lcs_score=lcs_pct,
                final_score=final_score,
                risk=risk,
                longest_block=longest_block,
                num_blocks=len(blocks),
                rare_shared=rare_shared,
                blocks=blocks,
                why_flagged=reasons,
                lcs_skipped=lcs_skipped,
                containment_score=containment_pct,
            )
        )

    results.sort(key=lambda r: (-r.final_score, -r.longest_block, r.file_a, r.file_b))
    return results, file_statuses
