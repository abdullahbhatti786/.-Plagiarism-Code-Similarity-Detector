"""Command-line interface for CodeSleuth.

Usage:
    python cli.py <folder_or_zip> [--template file] [--threshold 55] [--k 7]
                  [--k-text 5] [--language LANG] [--ignore-imports]
                  [--no-ignore-references] [--no-ignore-stopwords]
"""

from __future__ import annotations

import argparse
import sys

import config
from engine.file_loader import FileLoadError, load_from_path
from engine.report import analyze_submissions


def format_cli_report(report: dict) -> str:
    """Format scan summary, ranked pairs, and plagiarism groups for terminal output.

    Why: Gives instructors and graders an easy-to-read terminal view during demos.
    Time complexity: O(P + G) where P is pairs and G is groups.
    """
    s = report["summary"]
    cfg = report["settings"]
    lines: list[str] = []
    lines.append("=" * 78)
    lines.append("CodeSleuth — Code Similarity & Plagiarism Evidence Report")
    lines.append("Note: Similarity is evidence, not proof. Instructor review is required.")
    lines.append("=" * 78)
    overlap_note = ""
    if "files_with_overlap" in s and "no_overlap_files" in s:
        overlap_note = f" ({s['files_with_overlap']} with overlap, {len(s['no_overlap_files'])} zero non-template overlap)"
    lines.append(
        f"Files scanned: {s['files_scanned']}{overlap_note} | Possible pairs: {s['total_possible_pairs']} "
        f"| Flagged (>= {cfg['threshold']}%): {s['pairs_flagged']} "
        f"| Groups: {s['groups_count']} | Time: {s['elapsed_seconds']:.3f}s"
    )
    langs = report.get("languages", [])
    is_single_python = len(langs) == 1 and langs[0].get("id") == "python"
    ignore_imp_disp = (
        bool(cfg["ignore_imports"])
        if is_single_python
        else ("auto" if cfg["ignore_imports"] is None else cfg["ignore_imports"])
    )
    lines.append(
        f"Settings: k={cfg['k']}, threshold={cfg['threshold']}%, "
        f"ignore_imports={ignore_imp_disp}, "
        f"template={cfg['template_filename'] or 'None'}"
    )
    if not is_single_python and langs:
        lang_summary = ", ".join(f"{l['label']} ({l['files_count']})" for l in langs)
        lines.append(f"Languages: {lang_summary}")

    short_files = [
        fid for fid, status in sorted(report["file_statuses"].items()) if status != "OK"
    ]
    if short_files:
        if is_single_python:
            lines.append(f"Not enough data (< {config.MIN_TOKENS} tokens): {', '.join(short_files)}")
        else:
            lines.append(f"Not enough data: {', '.join(short_files)}")

    lines.append("")
    lines.append("RANKED PAIRS")
    lines.append("-" * 78)
    if is_single_python:
        header = (
            f"{'Rank':<5} {'Student A':<14} {'Student B':<14} "
            f"{'Score':>6} {'FP%':>6} {'LCS%':>6} {'Risk':<15} {'MaxBlk':>6} {'Blks':>5}"
        )
    else:
        header = (
            f"{'Rank':<5} {'Lang':<6} {'Student A':<13} {'Student B':<13} "
            f"{'Score':>6} {'FP%':>6} {'LCS%':>6} {'Risk':<15} {'MaxBlk':>6} {'Blks':>5}"
        )
    lines.append(header)
    lines.append("-" * 78)

    pairs = report["pairs"]
    if not pairs:
        lines.append("No overlapping pairs found after template and common-code filtering.")
    else:
        for idx, p in enumerate(pairs, start=1):
            if is_single_python:
                lines.append(
                    f"{idx:<5} {p['file_a']:<14} {p['file_b']:<14} "
                    f"{p['final_score']:>5.1f}% {p['fingerprint_score']:>5.1f}% "
                    f"{p['lcs_score']:>5.1f}% {p['risk']:<15} "
                    f"{p['longest_block']:>6} {p['num_blocks']:>5}"
                )
            else:
                lang_tag = (p.get("language") or "py")[:6]
                lines.append(
                    f"{idx:<5} {lang_tag:<6} {p['file_a']:<13} {p['file_b']:<13} "
                    f"{p['final_score']:>5.1f}% {p['fingerprint_score']:>5.1f}% "
                    f"{p['lcs_score']:>5.1f}% {p['risk']:<15} "
                    f"{p['longest_block']:>6} {p['num_blocks']:>5}"
                )

    lines.append("")
    lines.append("PLAGIARISM GROUPS (DFS / BFS Connected Components)")
    lines.append("-" * 78)
    groups = report["groups"]
    if not groups:
        lines.append(f"No groups found at threshold >= {cfg['threshold']}%.")
    else:
        for grp in groups:
            members_str = ", ".join(grp["members"])
            prefix = "" if is_single_python else f"[{grp.get('language_label', grp.get('language', ''))}] "
            lines.append(
                f"{prefix}Group {grp['group_id']} ({grp['size']} students, {grp['risk']} | "
                f"max {grp['max_score']:.1f}%, avg {grp['avg_score']:.1f}%): {members_str}"
            )

    if report.get("mass_similarity_alerts"):
        lines.append("")
        lines.append("MASS SIMILARITY ALERT")
        lines.append("-" * 78)
        for alert in report["mass_similarity_alerts"]:
            tag = "" if is_single_python else f"[{alert.get('language_label', alert.get('language', ''))}] "
            lines.append(f"{tag}ALERT: {alert['message']}")
            lines.append(f"Files: {', '.join(alert['files'])}")

    if report["warnings"]:
        lines.append("")
        lines.append("WARNINGS / SKIPPED FILES")
        for w in report["warnings"]:
            lines.append(f"  - {w}")

    lines.append("=" * 78)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, run the similarity engine, and print the report.

    Why: Entry point for terminal-based batch analysis.
    Time complexity: Dominated by analyze_submissions().
    """
    parser = argparse.ArgumentParser(
        description="CodeSleuth: Multi-Language Code & Prose Similarity Detector"
    )
    parser.add_argument("target", help="Path to a folder of submissions or a .zip archive")
    parser.add_argument("--template", default=None, help="Optional starter/template file")
    parser.add_argument(
        "--language",
        default=None,
        choices=sorted(config.LANGUAGE_PROFILES.keys()),
        help="Optional language group filter (default: detect and scan all supported groups)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=config.THRESHOLD,
        help=f"Flag threshold percentage (default: {config.THRESHOLD})",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=config.K,
        help=f"Code Rabin-Karp k-gram window size (default: {config.K})",
    )
    parser.add_argument(
        "--k-text",
        type=int,
        default=config.TEXT_K,
        help=f"Prose word k-gram window size (default: {config.TEXT_K})",
    )
    parser.add_argument(
        "--ignore-imports",
        action="store_true",
        help="Ignore import/#include/package lines across all code languages",
    )
    parser.add_argument(
        "--ignore-references",
        action=argparse.BooleanOptionalAction,
        default=config.IGNORE_REFERENCES,
        help="Ignore References/Bibliography sections in .txt/.docx (default: True)",
    )
    parser.add_argument(
        "--no-ignore-stopwords",
        action="store_true",
        help="Keep common English stopwords in .txt/.docx prose normalization",
    )

    args = parser.parse_args(argv)
    if args.k < 3 or args.k > 15:
        print("Error: --k must be between 3 and 15.", file=sys.stderr)
        return 2
    if args.k_text < 3 or args.k_text > 12:
        print("Error: --k-text must be between 3 and 12.", file=sys.stderr)
        return 2
    if not (0 <= args.threshold <= 100):
        print("Error: --threshold must be between 0 and 100.", file=sys.stderr)
        return 2

    try:
        submissions, template_sub, warnings = load_from_path(
            args.target, template_path=args.template
        )
    except FileLoadError as exc:
        print(f"Error loading submissions: {exc}", file=sys.stderr)
        return 1

    if args.language:
        submissions = [s for s in submissions if s.language == args.language]
        if template_sub is not None and template_sub.language != args.language:
            warnings.append(
                f"Template '{template_sub.filename}' ({template_sub.language}) ignored under --language {args.language}."
            )
            template_sub = None

    if len(submissions) < 2:
        print("Error: Need at least 2 valid submission files to compare.", file=sys.stderr)
        return 1

    report = analyze_submissions(
        submissions,
        template=template_sub,
        threshold=args.threshold,
        k=args.k,
        k_text=args.k_text,
        ignore_imports=True if args.ignore_imports else None,
        ignore_references=args.ignore_references,
        ignore_stopwords=not args.no_ignore_stopwords,
        warnings=warnings,
    )
    print(format_cli_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
