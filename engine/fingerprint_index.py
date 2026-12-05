"""Inverted fingerprint index with template filtering and rarity weighting.

Maps each k-gram fingerprint hash -> {file_id: [start_positions]} using Python's
hash table (dict), removes starter/template code, suppresses overly common
fingerprints, weights rare code higher via 1 + ln(N / df), and verifies exact
k-gram equality to guarantee hash collisions never produce false matches.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Optional

import config
from engine.normalizer import NormalizedFile
from engine.rabin_karp import rolling_kgram_hashes


@dataclass
class FingerprintIndex:
    """Hash-table inverted index over normalized student submissions.

    Why: Avoids comparing every pair blindly over raw tokens; lets scoring jump
    directly to pairs that actually share non-trivial fingerprints.
    Time complexity: O(T) total build time across T total tokens.
    """

    k: int
    num_files: int
    index: dict[int, dict[str, list[int]]] = field(default_factory=dict)
    df: dict[int, int] = field(default_factory=dict)
    weights: dict[int, float] = field(default_factory=dict)
    file_total_weights: dict[str, float] = field(default_factory=dict)
    tokens_by_file: dict[str, list[int]] = field(default_factory=dict)
    template_removed_count: int = 0
    common_removed_count: int = 0
    mass_similarity_alerts: list[dict] = field(default_factory=list)

    def get_weight(self, fp_hash: int) -> float:
        """Return the rarity weight for a surviving fingerprint hash.

        Why: Fingerprints shared by only 2-3 students carry more evidence than
        patterns shared by half the class.
        Time complexity: O(1).
        """
        return self.weights.get(fp_hash, 0.0)

    def get_shared_matches(
        self,
        file_a: str,
        file_b: str,
    ) -> tuple[float, int, list[tuple[int, int]]]:
        """Find collision-verified shared k-gram matches between two files.

        Why: Even though hash collisions are rare under MODULUS=10^9+7, checking
        actual k-token slices guarantees 100% accuracy before scoring or block
        extraction.
        Time complexity: O(U_A + M * k) where U_A is unique hashes in file_a and
        M is the number of matching (pos_a, pos_b) pairs.
        """
        tokens_a = self.tokens_by_file.get(file_a, [])
        tokens_b = self.tokens_by_file.get(file_b, [])

        shared_weight = 0.0
        rare_shared_count = 0
        matched_positions: list[tuple[int, int]] = []

        for fp_hash, file_map in self.index.items():
            if file_a not in file_map or file_b not in file_map:
                continue

            positions_a = file_map[file_a]
            positions_b = file_map[file_b]
            verified_any = False

            for pa in positions_a:
                gram_a = tokens_a[pa : pa + self.k]
                for pb in positions_b:
                    if gram_a == tokens_b[pb : pb + self.k]:
                        matched_positions.append((pa, pb))
                        verified_any = True

            if verified_any:
                shared_weight += self.weights[fp_hash]
                if self.df.get(fp_hash, 0) <= config.RARE_DF_MAX:
                    rare_shared_count += 1

        return shared_weight, rare_shared_count, matched_positions

    def candidate_pairs(self) -> list[tuple[str, str]]:
        """Discover all unique (file_a, file_b) pairs sharing at least one hash.

        Why: Pairs with zero shared surviving fingerprints cannot have any
        fingerprint score and are skipped cleanly via the inverted index.
        Time complexity: O(sum(df_h^2)) over surviving hashes.
        """
        pair_set: set[tuple[str, str]] = set()
        for file_map in self.index.values():
            fids = sorted(file_map.keys())
            for i in range(len(fids)):
                for j in range(i + 1, len(fids)):
                    pair_set.add((fids[i], fids[j]))
        return sorted(pair_set)


def _detect_mass_similarity_alerts(
    raw_index: dict[int, dict[str, list[int]]],
    normalized_files: list[NormalizedFile],
    tokens_by_file: dict[str, list[int]],
    k: int,
    common_ratio: float,
    common_min_files: int,
    common_alert_min_files: int,
    min_tokens: int = config.MIN_TOKENS,
    min_shared_ratio: float = config.MASS_SIMILARITY_RATIO,
) -> list[dict]:
    """Detect clusters of nearly identical files suppressed by the common-code filter.

    Why: If >50% of a class submits the exact same copied code (or an unreported
    starter template), the common-code filter removes their shared hashes. This
    safeguard inspects the unfiltered index to warn instructors manually.
    Time complexity: O(T + C^2 * U) where C is the small set of flagged candidate files.
    """
    n_files = len(normalized_files)
    if n_files < common_min_files:
        return []

    # Collect unfiltered (post-template) hash sets per eligible file
    hashes_by_file: dict[str, set[int]] = {}
    token_counts = {nf.file_id: len(nf.tokens) for nf in normalized_files}
    for fp_hash, file_map in raw_index.items():
        for fid in file_map:
            if token_counts.get(fid, 0) >= min_tokens:
                hashes_by_file.setdefault(fid, set()).add(fp_hash)

    # Identify candidate files where >= 90% of fingerprints are shared with >= common_alert_min_files others
    # AND include hashes suppressed by the common-code filter (df / N > common_ratio).
    candidates: list[str] = []
    for fid, f_hashes in sorted(hashes_by_file.items()):
        if not f_hashes:
            continue
        shared_with_many = 0
        suppressed_shared = 0
        for h in f_hashes:
            df_h = len(raw_index[h])
            if (df_h - 1) >= common_alert_min_files:
                shared_with_many += 1
                if (df_h / n_files) > common_ratio:
                    suppressed_shared += 1
        if (shared_with_many / len(f_hashes)) >= min_shared_ratio and (
            suppressed_shared / len(f_hashes)
        ) >= min_shared_ratio:
            candidates.append(fid)

    if len(candidates) <= common_alert_min_files:
        return []

    # Verify high unfiltered pairwise overlap between candidates (collision-safe)
    adj: dict[str, list[str]] = {c: [] for c in candidates}
    for i in range(len(candidates)):
        u = candidates[i]
        u_hashes = hashes_by_file[u]
        u_ints = tokens_by_file[u]
        for j in range(i + 1, len(candidates)):
            v = candidates[j]
            v_hashes = hashes_by_file[v]
            v_ints = tokens_by_file[v]
            denom = min(len(u_hashes), len(v_hashes))
            if denom == 0:
                continue

            common_cand = u_hashes & v_hashes
            verified_shared = 0
            for h in common_cand:
                p_u = raw_index[h][u][0]
                p_v = raw_index[h][v][0]
                if u_ints[p_u : p_u + k] == v_ints[p_v : p_v + k]:
                    verified_shared += 1

            if (verified_shared / denom) >= 0.85:
                adj[u].append(v)
                adj[v].append(u)

    # Connected components via iterative DFS stack
    visited: set[str] = set()
    alerts: list[dict] = []
    for start in candidates:
        if start in visited:
            continue
        comp: list[str] = []
        stack = [start]
        visited.add(start)
        while stack:
            curr = stack.pop()
            comp.append(curr)
            for nbr in adj[curr]:
                if nbr not in visited:
                    visited.add(nbr)
                    stack.append(nbr)
        comp.sort()

        if len(comp) > common_alert_min_files and (len(comp) / n_files) > common_ratio:
            pct = round(100.0 * len(comp) / n_files, 1)
            pct_str = f"{pct:.0f}%" if pct.is_integer() else f"{pct:.1f}%"
            alerts.append(
                {
                    "files": comp,
                    "count": len(comp),
                    "class_percent": pct,
                    "message": (
                        f"{len(comp)} files are nearly identical. This code was treated as common "
                        f"because it appears in {pct_str} of the class. It may be an unreported "
                        "starter template or mass copying. Review manually."
                    ),
                }
            )

    return alerts


def build_fingerprint_index(
    normalized_files: list[NormalizedFile],
    template_file: Optional[NormalizedFile] = None,
    k: int = config.K,
    common_ratio: float = config.COMMON_RATIO,
    common_min_files: int = config.COMMON_FILTER_MIN_FILES,
    common_alert_min_files: int = config.COMMON_ALERT_MIN_FILES,
    max_positions_per_hash: int = config.MAX_POSITIONS_PER_HASH,
    min_tokens: int = config.MIN_TOKENS,
) -> FingerprintIndex:
    """Build and filter the inverted index over all normalized student files.

    Why: Combines Rabin-Karp hashing, template exclusion, common-code removal,
    and IDF-style rarity weighting in one deterministic step.
    Time complexity: O(T) average case across T total tokens in all files.
    """
    n_files = len(normalized_files)
    raw_index: dict[int, dict[str, list[int]]] = {}
    tokens_by_file: dict[str, list[int]] = {}

    # Step 1: Hash every k-gram of every student file into the inverted index
    for nf in normalized_files:
        tokens_by_file[nf.file_id] = nf.token_ints
        for fp_hash, pos in rolling_kgram_hashes(nf.token_ints, k=k):
            file_map = raw_index.setdefault(fp_hash, {})
            pos_list = file_map.setdefault(nf.file_id, [])
            # Cap repeated positions per hash per file to prevent loop inflation
            if len(pos_list) < max_positions_per_hash:
                pos_list.append(pos)

    # Step 2: Build template k-gram lookup (collision-safe) and remove template matches
    template_removed = 0
    if template_file is not None and len(template_file.token_ints) >= k:
        template_grams: dict[int, set[tuple[int, ...]]] = {}
        t_ints = template_file.token_ints
        for fp_hash, pos in rolling_kgram_hashes(t_ints, k=k):
            template_grams.setdefault(fp_hash, set()).add(tuple(t_ints[pos : pos + k]))

        for fp_hash in list(raw_index.keys()):
            if fp_hash not in template_grams:
                continue
            t_gram_set = template_grams[fp_hash]
            file_map = raw_index[fp_hash]
            for fid in list(file_map.keys()):
                s_ints = tokens_by_file[fid]
                kept = [
                    p for p in file_map[fid] if tuple(s_ints[p : p + k]) not in t_gram_set
                ]
                if kept:
                    file_map[fid] = kept
                else:
                    del file_map[fid]
            if not file_map:
                del raw_index[fp_hash]
                template_removed += 1

    # Step 3: Check unfiltered index for mass-similarity cases before common-code filtering
    mass_alerts = _detect_mass_similarity_alerts(
        raw_index=raw_index,
        normalized_files=normalized_files,
        tokens_by_file=tokens_by_file,
        k=k,
        common_ratio=common_ratio,
        common_min_files=common_min_files,
        common_alert_min_files=common_alert_min_files,
        min_tokens=min_tokens,
    )

    # Step 4: Compute document frequency (df) and remove overly common hashes when N >= 5
    common_removed = 0
    filtered_index: dict[int, dict[str, list[int]]] = {}
    df_map: dict[int, int] = {}

    for fp_hash, file_map in raw_index.items():
        df_val = len(file_map)
        if n_files >= common_min_files and (df_val / n_files) > common_ratio:
            common_removed += 1
            continue
        filtered_index[fp_hash] = file_map
        df_map[fp_hash] = df_val

    # Step 5: Compute rarity weight 1 + ln(N / df) and total weight per file
    weights: dict[int, float] = {}
    file_total_weights: dict[str, float] = {nf.file_id: 0.0 for nf in normalized_files}

    for fp_hash, file_map in filtered_index.items():
        df_val = df_map[fp_hash]
        w = 1.0 + math.log(max(1, n_files) / df_val)
        weights[fp_hash] = w
        for fid in file_map:
            file_total_weights[fid] += w

    return FingerprintIndex(
        k=k,
        num_files=n_files,
        index=filtered_index,
        df=df_map,
        weights=weights,
        file_total_weights=file_total_weights,
        tokens_by_file=tokens_by_file,
        template_removed_count=template_removed,
        common_removed_count=common_removed,
        mass_similarity_alerts=mass_alerts,
    )
