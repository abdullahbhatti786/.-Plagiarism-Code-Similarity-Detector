"""End-to-end scan orchestration, report persistence, heatmap ordering, and CSV export.

Ties together file loading, normalization, Rabin-Karp fingerprinting, inverted
indexing, LCS scoring, and graph clustering into a single clean pipeline used by
both the CLI and the Flask web application.
"""

from __future__ import annotations

import csv
import io
import json
import os
import time
import uuid
from typing import Optional

import config
from engine.file_loader import Submission
from engine.fingerprint_index import build_fingerprint_index
from engine.graph_cluster import find_plagiarism_groups
from engine.languages import get_language_spec
from engine.normalizer import NormalizedFile, build_shared_vocabulary, normalize_submission
from engine.scoring import PairResult, score_all_pairs


def build_heatmap_order(
    file_ids: list[str],
    groups: list[dict],
    pair_lookup: dict[tuple[str, str], float],
) -> tuple[list[str], list[list[Optional[float]]]]:
    """Order students so clustered groups sit adjacent along the heatmap diagonal.

    Why: Grouping suspected rings together makes dark high-similarity blocks
    immediately visible on the pairwise matrix.
    Time complexity: O(V^2) where V is the number of submissions.
    """
    ordered: list[str] = []
    seen: set[str] = set()

    for grp in groups:
        for member in grp["members"]:
            if member not in seen:
                ordered.append(member)
                seen.add(member)

    for fid in sorted(file_ids):
        if fid not in seen:
            ordered.append(fid)
            seen.add(fid)

    matrix: list[list[Optional[float]]] = []
    for row_id in ordered:
        row_vals: list[Optional[float]] = []
        for col_id in ordered:
            if row_id == col_id:
                row_vals.append(None)  # Diagonal represents self-comparison
            else:
                key = (row_id, col_id) if row_id < col_id else (col_id, row_id)
                row_vals.append(pair_lookup.get(key, 0.0))
        matrix.append(row_vals)

    return ordered, matrix


def _pair_lookup_from_dicts(pair_dicts: list[dict]) -> dict[tuple[str, str], float]:
    """Build a symmetric (file_a, file_b) -> score lookup for heatmap building.

    Why: Shared by both initial analysis and live threshold regrouping.
    Time complexity: O(P) where P is the number of pairs.
    """
    lookup: dict[tuple[str, str], float] = {}
    for p in pair_dicts:
        if p.get("risk") != "Not enough data":
            a, b = p["file_a"], p["file_b"]
            key = (a, b) if a < b else (b, a)
            lookup[key] = p["final_score"]
    return lookup


def _normalize_group(
    lang_subs: list[Submission],
    lang_template: Optional[Submission],
    options: dict,
) -> tuple[list[NormalizedFile], Optional[NormalizedFile], dict[str, int]]:
    """Normalize all files in one language group with one shared vocabulary.

    Why: Ensures every extension uses its registered normalizer while keeping
    token IDs consistent within the same language group.
    Time complexity: O(T) where T is total characters in the group.
    """
    normalized_students: list[NormalizedFile] = []
    for sub in lang_subs:
        spec = get_language_spec(sub.extension or sub.filename)
        if spec is not None:
            nf = spec.normalizer(sub, **options)
        else:
            nf = normalize_submission(sub, ignore_imports=options.get("ignore_imports"))
        normalized_students.append(nf)

    normalized_template = None
    if lang_template is not None:
        t_spec = get_language_spec(lang_template.extension or lang_template.filename)
        if t_spec is not None:
            normalized_template = t_spec.normalizer(lang_template, **options)
        else:
            normalized_template = normalize_submission(
                lang_template, ignore_imports=options.get("ignore_imports")
            )

    all_nfs = list(normalized_students)
    if normalized_template is not None:
        all_nfs.append(normalized_template)
    vocab = build_shared_vocabulary(all_nfs)
    return normalized_students, normalized_template, vocab


def analyze_submissions(
    submissions: list[Submission],
    template: Optional[Submission] = None,
    threshold: float = config.THRESHOLD,
    k: Optional[int] = None,
    k_code: Optional[int] = None,
    k_text: Optional[int] = None,
    ignore_imports: bool = config.IGNORE_IMPORTS,
    ignore_references: bool = config.IGNORE_REFERENCES,
    ignore_stopwords: bool = config.IGNORE_STOPWORDS,
    language_filter: Optional[str] = None,
    warnings: Optional[list[str]] = None,
) -> dict:
    """Run CodeSleuth per language group and merge results into one JSON-safe report.

    Why: Files from different language groups (e.g. Python vs C++ vs Text) are
    never compared with each other, while same-group extensions (.py + .ipynb,
    .txt + .docx) are compared together under their group's profile.
    Time complexity: Sum across groups of O(T_g + C_g * (U_g + n * m) + V_g^2).
    """
    start_time = time.perf_counter()
    run_warnings = list(warnings or [])

    eff_k_code = k_code if k_code is not None else (k if k is not None else config.K)
    eff_k_text = k_text if k_text is not None else config.TEXT_K

    active_submissions = list(submissions)
    if language_filter:
        active_submissions = [s for s in active_submissions if s.language == language_filter]

    # Group submissions by language group
    grouped_subs: dict[str, list[Submission]] = {}
    for sub in active_submissions:
        grouped_subs.setdefault(sub.language, []).append(sub)

    if template is not None and template.language not in grouped_subs:
        run_warnings.append(
            f"Starter template '{template.filename}' ({template.language}) was not applied "
            f"because no {template.language} submissions were included."
        )

    all_pairs: list[dict] = []
    all_groups: list[dict] = []
    all_alerts: list[dict] = []
    files_meta: dict[str, dict] = {}
    file_statuses: dict[str, str] = {}
    heatmaps_by_language: dict[str, dict] = {}
    language_summaries: list[dict] = []

    total_possible_pairs = 0
    total_vocab = 0
    total_tpl_removed = 0
    total_common_removed = 0
    flagged_total = 0

    for lang in sorted(grouped_subs.keys()):
        lang_subs = grouped_subs[lang]
        profile = config.LANGUAGE_PROFILES.get(lang, config.LANGUAGE_PROFILES["python"])
        lang_kind = profile["kind"]
        lang_label = profile["label"]
        unit_label = "sentences" if lang_kind == "prose" else "lines"
        lang_k = eff_k_text if lang_kind == "prose" else eff_k_code
        lang_min_tokens = profile["min_tokens"]
        lang_min_block = profile["min_block_lines"]
        lang_template = (
            template if (template is not None and template.language == lang) else None
        )

        norm_options = {
            "ignore_imports": ignore_imports,
            "ignore_references": ignore_references,
            "ignore_stopwords": ignore_stopwords,
        }
        nfs, tpl_nf, vocab = _normalize_group(lang_subs, lang_template, norm_options)
        index = build_fingerprint_index(
            nfs,
            template_file=tpl_nf,
            k=lang_k,
            min_tokens=lang_min_tokens,
        )
        pair_results, lang_statuses = score_all_pairs(
            nfs,
            index,
            template_file=tpl_nf,
            min_tokens=lang_min_tokens,
            min_block_lines=lang_min_block,
            kind=lang_kind,
        )

        lang_file_ids = [sub.id for sub in lang_subs]
        groups_dfs = find_plagiarism_groups(
            lang_file_ids, pair_results, threshold=threshold, algorithm="dfs"
        )
        groups_bfs = find_plagiarism_groups(
            lang_file_ids, pair_results, threshold=threshold, algorithm="bfs"
        )
        # Sanity verification that DFS and BFS agree
        assert [g.members for g in groups_dfs] == [g.members for g in groups_bfs]

        lang_groups_dicts = []
        for g in groups_dfs:
            gd = g.to_dict()
            gd["language"] = lang
            gd["language_label"] = lang_label
            lang_groups_dicts.append(gd)
            all_groups.append(gd)

        lang_pairs_dicts = []
        for p in pair_results:
            pd = p.to_dict()
            pd["language"] = lang
            pd["language_label"] = lang_label
            pd["unit_label"] = unit_label
            lang_pairs_dicts.append(pd)
            all_pairs.append(pd)

        for alert in index.mass_similarity_alerts:
            a_copy = dict(alert)
            a_copy["language"] = lang
            a_copy["language_label"] = lang_label
            all_alerts.append(a_copy)

        lang_flagged = sum(
            1
            for p in pair_results
            if p.risk != "Not enough data" and p.final_score >= threshold
        )
        flagged_total += lang_flagged

        lang_lookup = _pair_lookup_from_dicts(lang_pairs_dicts)
        hm_order, hm_matrix = build_heatmap_order(lang_file_ids, lang_groups_dicts, lang_lookup)
        heatmaps_by_language[lang] = {"order": hm_order, "matrix": hm_matrix}

        sub_by_id = {sub.id: sub for sub in lang_subs}
        for nf in nfs:
            sub = sub_by_id[nf.file_id]
            status = lang_statuses.get(nf.file_id, "OK")
            file_statuses[nf.file_id] = status
            files_meta[nf.file_id] = {
                "id": nf.file_id,
                "filename": nf.filename,
                "language": lang,
                "language_label": lang_label,
                "kind": lang_kind,
                "extension": sub.extension,
                "unit_label": unit_label,
                "metadata": sub.metadata,
                "line_count": len(sub.lines),
                "token_count": len(nf.tokens),
                "mode": nf.mode,
                "status": status,
                "raw_text": sub.raw_text,
                "lines": sub.lines,
                "cleaned_text": nf.cleaned_text,
            }

        n_lang = len(lang_subs)
        total_possible_pairs += n_lang * (n_lang - 1) // 2
        total_vocab += len(vocab)
        total_tpl_removed += index.template_removed_count
        total_common_removed += index.common_removed_count

        lang_overlap_ids: set[str] = set()
        for p in lang_pairs_dicts:
            if p["risk"] != "Not enough data":
                lang_overlap_ids.add(p["file_a"])
                lang_overlap_ids.add(p["file_b"])
        lang_no_overlap = sorted(
            fid
            for fid in lang_file_ids
            if lang_statuses.get(fid, "OK") == "OK" and fid not in lang_overlap_ids
        )

        language_summaries.append(
            {
                "id": lang,
                "label": lang_label,
                "kind": lang_kind,
                "unit_label": unit_label,
                "k": lang_k,
                "files_count": n_lang,
                "files_with_overlap": len(lang_overlap_ids),
                "no_overlap_files": lang_no_overlap,
                "pairs_flagged": lang_flagged,
                "groups_count": len(lang_groups_dicts),
            }
        )

    # Global ordering across all language groups
    all_pairs.sort(key=lambda r: (-r["final_score"], -r["longest_block"], r["file_a"], r["file_b"]))
    all_groups.sort(key=lambda g: (-g["max_score"], -g["avg_score"], -g["size"], g["members"][0]))
    for idx, grp in enumerate(all_groups, start=1):
        grp["group_id"] = idx

    all_file_ids = sorted(sub.id for sub in active_submissions)
    global_lookup = _pair_lookup_from_dicts(all_pairs)
    heatmap_order, heatmap_matrix = build_heatmap_order(all_file_ids, all_groups, global_lookup)

    scored_only = [p["final_score"] for p in all_pairs if p["risk"] != "Not enough data"]
    highest_similarity = round(max(scored_only), 1) if scored_only else 0.0
    overlap_file_ids: set[str] = set()
    for p in all_pairs:
        if p["risk"] != "Not enough data":
            overlap_file_ids.add(p["file_a"])
            overlap_file_ids.add(p["file_b"])
    no_overlap_files = sorted(
        fid
        for fid in all_file_ids
        if file_statuses.get(fid, "OK") == "OK" and fid not in overlap_file_ids
    )
    short_files_count = sum(1 for fid in all_file_ids if file_statuses.get(fid, "OK") != "OK")
    elapsed = round(time.perf_counter() - start_time, 3)

    return {
        "settings": {
            "threshold": threshold,
            "k": eff_k_code,
            "k_code": eff_k_code,
            "k_text": eff_k_text,
            "ignore_imports": ignore_imports,
            "ignore_references": ignore_references,
            "ignore_stopwords": ignore_stopwords,
            "has_template": template is not None,
            "template_filename": template.filename if template else None,
            "template_language": template.language if template else None,
        },
        "summary": {
            "files_scanned": len(active_submissions),
            "files_with_overlap": len(overlap_file_ids),
            "no_overlap_files": no_overlap_files,
            "short_files_count": short_files_count,
            "total_possible_pairs": total_possible_pairs,
            "candidate_pairs_scored": len(all_pairs),
            "pairs_flagged": flagged_total,
            "groups_count": len(all_groups),
            "highest_similarity": highest_similarity,
            "elapsed_seconds": elapsed,
            "vocab_size": total_vocab,
            "template_hashes_removed": total_tpl_removed,
            "common_hashes_removed": total_common_removed,
        },
        "languages": language_summaries,
        "file_ids": all_file_ids,
        "file_statuses": file_statuses,
        "files": files_meta,
        "pairs": all_pairs,
        "groups": all_groups,
        "heatmap": {
            "order": heatmap_order,
            "matrix": heatmap_matrix,
        },
        "heatmaps_by_language": heatmaps_by_language,
        "mass_similarity_alerts": all_alerts,
        "warnings": run_warnings,
    }


def recompute_groups_for_threshold(
    run_data: dict,
    threshold: float,
    language: Optional[str] = None,
) -> dict:
    """Recompute plagiarism groups per language and flagged count for a new threshold.

    Why: Powers the live threshold slider and language selector on the Results
    page without re-running tokenization or LCS, never merging distinct languages.
    Time complexity: O(P + V + E) where P is scored pairs.
    """
    files_meta = run_data.get("files", {})
    all_pairs = run_data.get("pairs", [])
    all_file_ids = run_data.get("file_ids", [])

    # Partition files and pairs by language group
    langs = sorted({files_meta.get(fid, {}).get("language", "python") for fid in all_file_ids})
    if language and language != "ALL":
        langs = [l for l in langs if l == language]

    groups_dicts: list[dict] = []
    flagged_count = 0
    scoped_file_ids: list[str] = []
    scoped_pairs: list[dict] = []

    for lang in langs:
        lang_fids = [
            fid for fid in all_file_ids if files_meta.get(fid, {}).get("language", "python") == lang
        ]
        scoped_file_ids.extend(lang_fids)
        lang_pair_dicts = [p for p in all_pairs if p.get("language", "python") == lang]
        scoped_pairs.extend(lang_pair_dicts)

        pair_objects = [
            PairResult(
                file_a=p["file_a"],
                file_b=p["file_b"],
                fingerprint_score=p["fingerprint_score"],
                lcs_score=p["lcs_score"],
                final_score=p["final_score"],
                risk=p["risk"],
                longest_block=p["longest_block"],
                num_blocks=p["num_blocks"],
                rare_shared=p["rare_shared"],
                why_flagged=p.get("why_flagged", []),
                lcs_skipped=p.get("lcs_skipped", False),
            )
            for p in lang_pair_dicts
        ]
        lang_groups = find_plagiarism_groups(
            lang_fids, pair_objects, threshold=threshold, algorithm="dfs"
        )
        label = config.LANGUAGE_PROFILES.get(lang, {}).get("label", lang)
        for g in lang_groups:
            gd = g.to_dict()
            gd["language"] = lang
            gd["language_label"] = label
            groups_dicts.append(gd)

        flagged_count += sum(
            1
            for p in pair_objects
            if p.risk != "Not enough data" and p.final_score >= threshold
        )

    groups_dicts.sort(key=lambda g: (-g["max_score"], -g["avg_score"], -g["size"], g["members"][0]))
    for idx, gd in enumerate(groups_dicts, start=1):
        gd["group_id"] = idx

    pair_lookup = _pair_lookup_from_dicts(scoped_pairs)
    heatmap_order, heatmap_matrix = build_heatmap_order(scoped_file_ids, groups_dicts, pair_lookup)

    return {
        "threshold": threshold,
        "language": language or "ALL",
        "pairs_flagged": flagged_count,
        "groups_count": len(groups_dicts),
        "groups": groups_dicts,
        "heatmap": {
            "order": heatmap_order,
            "matrix": heatmap_matrix,
        },
    }


def save_run(run_data: dict, runs_dir: str = config.RUNS_DIR) -> str:
    """Persist a scan result to runs/<run_id>/result.json and return run_id.

    Why: Allows bookmarkable result/pair URLs and fast API retrieval in Flask.
    Time complexity: O(S) where S is the serialized JSON size.
    """
    run_id = uuid.uuid4().hex[:12]
    run_folder = os.path.join(runs_dir, run_id)
    os.makedirs(run_folder, exist_ok=True)
    payload = dict(run_data)
    payload["run_id"] = run_id
    out_path = os.path.join(run_folder, "result.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return run_id


def load_run(run_id: str, runs_dir: str = config.RUNS_DIR) -> Optional[dict]:
    """Load a previously saved scan result safely by run_id.

    Why: Rejects unsafe characters in run_id to prevent path traversal.
    Time complexity: O(S) where S is the JSON file size.
    """
    if not run_id or not run_id.isalnum():
        return None
    path = os.path.join(runs_dir, run_id, "result.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def export_pairs_csv(run_data: dict) -> str:
    """Serialize ranked pair results into CSV format for instructor spreadsheets.

    Why: Instructors frequently archive flagged similarity summaries in Excel/CSV.
    Time complexity: O(P) where P is the number of scored pairs.
    """
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Rank",
            "Language",
            "Student A",
            "Student B",
            "Final Similarity (%)",
            "Fingerprint Match (%)",
            "LCS Match (%)",
            "Risk Level",
            "Longest Block (units)",
            "Matching Blocks",
            "Rare Shared Fingerprints",
        ]
    )
    for idx, p in enumerate(run_data.get("pairs", []), start=1):
        writer.writerow(
            [
                idx,
                p.get("language", "python"),
                p["file_a"],
                p["file_b"],
                p["final_score"],
                p["fingerprint_score"],
                p["lcs_score"],
                p["risk"],
                p["longest_block"],
                p["num_blocks"],
                p["rare_shared"],
            ]
        )
    alerts = run_data.get("mass_similarity_alerts", [])
    if alerts:
        writer.writerow([])
        writer.writerow(["MASS SIMILARITY ALERT", "Language", "Count", "Ratio", "Message", "Files"])
        for alert in alerts:
            writer.writerow(
                [
                    "ALERT",
                    alert.get("language", ""),
                    alert.get("count", ""),
                    alert.get("ratio", ""),
                    alert.get("message", ""),
                    ", ".join(alert.get("files", [])),
                ]
            )
    return buf.getvalue()
