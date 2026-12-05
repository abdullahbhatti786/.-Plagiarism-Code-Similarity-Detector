"""Flask web application for CodeSleuth.

Provides an offline-capable web UI and JSON/CSV API for uploading student
submissions, inspecting ranked pairs, heatmaps, group graphs, and side-by-side
highlighted code comparisons. Never executes student code.
"""

from __future__ import annotations

import math
import os
import re
import unicodedata
from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

import config
from engine.file_loader import FileLoadError, load_uploaded_items
from engine.prose_normalizer import ENGLISH_STOPWORDS
from engine.report import (
    analyze_submissions,
    export_pairs_csv,
    load_run,
    recompute_groups_for_threshold,
    save_run,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_TOTAL_UPLOAD_BYTES + (10 * 1024 * 1024)


def _render_index(
    error: str | None = None,
    status: int = 200,
    threshold: int | float = config.THRESHOLD,
    k_val: int = config.K,
    k_text_val: int = config.TEXT_K,
    ignore_imports: bool = config.IGNORE_IMPORTS,
    ignore_references: bool = config.IGNORE_REFERENCES,
    ignore_stopwords: bool = config.IGNORE_STOPWORDS,
):
    """Render index.html with current/default settings and optional error message."""
    html = render_template(
        "index.html",
        error=error,
        default_threshold=int(threshold),
        default_k=k_val,
        default_k_text=k_text_val,
        default_ignore_imports=ignore_imports,
        default_ignore_references=ignore_references,
        default_ignore_stopwords=ignore_stopwords,
    )
    return html, status


@app.errorhandler(413)
def handle_payload_too_large(_err):
    """Return a friendly upload-limit error when request size exceeds limit."""
    return _render_index(
        error="Uploaded files exceed the maximum allowed total upload size.",
        status=413,
    )


@app.route("/", methods=["GET"])
def index():
    """Render the home/upload page.

    Why: Entry point where instructors drag-and-drop submissions and pick settings.
    Time complexity: O(1).
    """
    html, _status = _render_index()
    return html


@app.route("/analyze", methods=["POST"])
def analyze():
    """Validate uploaded files, run the detection engine, persist JSON, and redirect.

    Why: Separates upload processing from result viewing via Post/Redirect/Get
    so results pages can be refreshed or shared safely.
    Time complexity: Dominated by analyze_submissions().
    """
    uploaded_files = request.files.getlist("files")
    zip_files = request.files.getlist("zip_file")
    template_storage = request.files.get("template")

    try:
        threshold = float(request.form.get("threshold", config.THRESHOLD))
        k_val = int(request.form.get("k_code", request.form.get("k", config.K)))
        k_text_val = int(request.form.get("k_text", config.TEXT_K))
    except (TypeError, ValueError):
        return _render_index(
            error="Invalid threshold or fingerprint size (k) value.",
            status=400,
        )

    if math.isnan(threshold) or math.isinf(threshold) or not (0 <= threshold <= 100):
        return _render_index(
            error="Threshold must be between 0 and 100.",
            status=400,
        )

    if k_val < 3 or k_val > 15:
        return _render_index(
            error="Fingerprint size (k) must be between 3 and 15.",
            status=400,
        )

    if k_text_val < 3 or k_text_val > 12:
        return _render_index(
            error="Prose fingerprint size (k) must be between 3 and 12.",
            status=400,
        )

    toggles_present = request.form.get("form_toggles_present") == "1"
    ignore_imports = request.form.get("ignore_imports") in ("on", "true", "1", "yes")
    if "ignore_references" in request.form:
        ignore_references = request.form.get("ignore_references") in ("on", "true", "1", "yes")
    else:
        ignore_references = False if toggles_present else config.IGNORE_REFERENCES

    if "ignore_stopwords" in request.form:
        ignore_stopwords = request.form.get("ignore_stopwords") in ("on", "true", "1", "yes")
    else:
        ignore_stopwords = False if toggles_present else config.IGNORE_STOPWORDS

    file_items: list[tuple[str, bytes]] = []
    for fs in uploaded_files:
        if fs and fs.filename:
            file_items.append((fs.filename, fs.read()))

    zip_items: list[tuple[str, bytes]] = []
    for fs in zip_files:
        if fs and fs.filename:
            zip_items.append((fs.filename, fs.read()))

    template_item = None
    if template_storage and template_storage.filename:
        template_item = (template_storage.filename, template_storage.read())

    if not file_items and not zip_items:
        return _render_index(
            error="Please upload at least two supported files or a .zip archive.",
            status=400,
            threshold=threshold,
            k_val=k_val,
            k_text_val=k_text_val,
            ignore_imports=ignore_imports,
            ignore_references=ignore_references,
            ignore_stopwords=ignore_stopwords,
        )

    try:
        submissions, template_sub, warnings = load_uploaded_items(
            file_items=file_items,
            zip_items=zip_items,
            template_item=template_item,
        )
    except FileLoadError as exc:
        return _render_index(
            error=str(exc),
            status=400,
            threshold=threshold,
            k_val=k_val,
            k_text_val=k_text_val,
            ignore_imports=ignore_imports,
            ignore_references=ignore_references,
            ignore_stopwords=ignore_stopwords,
        )

    if len(submissions) < 2:
        msg = "At least 2 valid submissions are required for comparison."
        if warnings:
            msg += " Skipped: " + "; ".join(warnings[:3])
        return _render_index(
            error=msg,
            status=400,
            threshold=threshold,
            k_val=k_val,
            k_text_val=k_text_val,
            ignore_imports=ignore_imports,
            ignore_references=ignore_references,
            ignore_stopwords=ignore_stopwords,
        )

    report = analyze_submissions(
        submissions=submissions,
        template=template_sub,
        threshold=threshold,
        k=k_val,
        k_text=k_text_val,
        ignore_imports=ignore_imports,
        ignore_references=ignore_references,
        ignore_stopwords=ignore_stopwords,
        warnings=warnings,
    )
    run_id = save_run(report, runs_dir=config.RUNS_DIR)
    return redirect(url_for("results", run_id=run_id))


@app.route("/results/<run_id>", methods=["GET"])
def results(run_id: str):
    """Render the scan results dashboard (ranked pairs, heatmap, group graph).

    Why: Displays all overview evidence while supporting live threshold updates.
    Time complexity: O(S) to load saved JSON.
    """
    run_data = load_run(run_id, runs_dir=config.RUNS_DIR)
    if run_data is None:
        abort(404)
    return render_template("results.html", run=run_data, run_id=run_id)


def _build_word_highlight_segments(
    lines: list[str],
    blocks: list[dict],
    side: str,
    ignore_stopwords: bool,
) -> list[list[tuple[str, int | None, str | None]]]:
    """Split raw lines into (text, block_idx, anchor_id) segments for word-range blocks.

    Why: Single-sentence prose (such as an essay with periods replaced by commas)
    lives on line 1, so highlighting needs inline word-span markers instead of
    whole-line highlighting.
    Time complexity: O(C + B) where C is character count across lines and B is blocks.
    """
    start_key = "a_start" if side == "left" else "b_start"
    end_key = "a_end" if side == "left" else "b_end"
    word_blocks = [
        (b_idx, blk[start_key], blk[end_key])
        for b_idx, blk in enumerate(blocks)
        if blk.get("unit") == "word"
    ]
    if not word_blocks:
        return []

    word_re = re.compile(r"[a-z0-9]+(?:\.[a-z0-9]+)*")
    token_idx = 0
    seen_anchors: set[int] = set()
    all_line_segments: list[list[tuple[str, int | None, str | None]]] = []

    for line in lines:
        segments: list[tuple[str, int | None, str | None]] = []
        norm_line = unicodedata.normalize("NFKC", line).lower()
        cursor = 0
        for m in word_re.finditer(norm_line):
            word = m.group(0)
            if word.isdigit():
                continue
            if ignore_stopwords and word in ENGLISH_STOPWORDS:
                continue
            token_idx += 1
            matched_blk = None
            for b_idx, w_start, w_end in word_blocks:
                if w_start <= token_idx <= w_end:
                    matched_blk = b_idx
                    break
            if m.start() > cursor:
                segments.append((line[cursor:m.start()], None, None))
            anchor = None
            if matched_blk is not None and matched_blk not in seen_anchors:
                seen_anchors.add(matched_blk)
                anchor = f"{side}-word-blk-{matched_blk}"
            segments.append((line[m.start():m.end()], matched_blk, anchor))
            cursor = m.end()
        if cursor < len(line):
            segments.append((line[cursor:], None, None))
        if not segments:
            segments.append((line, None, None))
        all_line_segments.append(segments)

    return all_line_segments


@app.route("/pair/<run_id>/<file_a>/<file_b>", methods=["GET"])
def pair_detail(run_id: str, file_a: str, file_b: str):
    """Render the side-by-side comparison page for a specific submission pair.

    Why: Shows exact highlighted matching blocks and evidence metrics so the
    instructor can verify similarity visually.
    Time complexity: O(P + L) where P is pairs and L is file lines.
    """
    run_data = load_run(run_id, runs_dir=config.RUNS_DIR)
    if run_data is None:
        abort(404)

    files = run_data.get("files", {})
    if file_a not in files or file_b not in files or file_a == file_b:
        abort(404)

    pairs = run_data.get("pairs", [])
    pair_index = None
    pair_obj = None
    swapped = False

    for idx, p in enumerate(pairs):
        if p["file_a"] == file_a and p["file_b"] == file_b:
            pair_index = idx
            pair_obj = p
            break
        if p["file_a"] == file_b and p["file_b"] == file_a:
            pair_index = idx
            pair_obj = p
            swapped = True
            break

    # If the pair shared zero fingerprints (not in candidate pairs), synthesize a 0% record
    if pair_obj is None:
        status_a = run_data.get("file_statuses", {}).get(file_a, "OK")
        status_b = run_data.get("file_statuses", {}).get(file_b, "OK")
        is_short = status_a != "OK" or status_b != "OK"
        pair_obj = {
            "file_a": file_a,
            "file_b": file_b,
            "fingerprint_score": 0.0,
            "lcs_score": 0.0,
            "final_score": 0.0,
            "risk": "Not enough data" if is_short else "None",
            "longest_block": 0,
            "num_blocks": 0,
            "rare_shared": 0,
            "blocks": [],
            "why_flagged": [
                "No shared non-template k-gram fingerprints were found between these submissions."
            ],
            "lcs_skipped": True,
        }
    elif swapped:
        # Align block start/end fields so file_a matches the left pane and file_b the right
        aligned_blocks = [
            {
                "a_start": blk["b_start"],
                "a_end": blk["b_end"],
                "b_start": blk["a_start"],
                "b_end": blk["a_end"],
                "a_lines": blk["b_lines"],
                "b_lines": blk["a_lines"],
                **({"unit": blk["unit"]} if "unit" in blk else {}),
            }
            for blk in pair_obj.get("blocks", [])
        ]
        pair_obj = dict(pair_obj)
        pair_obj["file_a"] = file_a
        pair_obj["file_b"] = file_b
        pair_obj["blocks"] = aligned_blocks

    # Map line numbers (1-based) to block index (0..N-1) for left and right files
    left_line_blocks: dict[int, int] = {}
    right_line_blocks: dict[int, int] = {}
    for b_idx, blk in enumerate(pair_obj.get("blocks", [])):
        if blk.get("unit") == "word":
            continue
        for ln in range(blk["a_start"], blk["a_end"] + 1):
            left_line_blocks.setdefault(ln, b_idx)
        for ln in range(blk["b_start"], blk["b_end"] + 1):
            right_line_blocks.setdefault(ln, b_idx)

    ignore_sw = bool(run_data.get("settings", {}).get("ignore_stopwords", True))
    left_word_segments = _build_word_highlight_segments(
        files[file_a]["lines"], pair_obj.get("blocks", []), "left", ignore_sw
    )
    right_word_segments = _build_word_highlight_segments(
        files[file_b]["lines"], pair_obj.get("blocks", []), "right", ignore_sw
    )

    prev_pair = None
    next_pair = None
    if pair_index is not None:
        if pair_index > 0:
            prev_pair = pairs[pair_index - 1]
        if pair_index + 1 < len(pairs):
            next_pair = pairs[pair_index + 1]

    return render_template(
        "pair.html",
        run=run_data,
        run_id=run_id,
        pair=pair_obj,
        left_file=files[file_a],
        right_file=files[file_b],
        left_line_blocks=left_line_blocks,
        right_line_blocks=right_line_blocks,
        left_word_segments=left_word_segments,
        right_word_segments=right_word_segments,
        prev_pair=prev_pair,
        next_pair=next_pair,
    )


@app.route("/api/run/<run_id>", methods=["GET"])
def api_run(run_id: str):
    """Return full saved scan JSON (excluding raw source blobs for compact response).

    Why: Allows programmatic inspection and frontend scripts to query run state.
    Time complexity: O(S).
    """
    run_data = load_run(run_id, runs_dir=config.RUNS_DIR)
    if run_data is None:
        return jsonify({"error": "Run not found"}), 404
    return jsonify(run_data)


@app.route("/api/run/<run_id>/groups", methods=["GET"])
def api_run_groups(run_id: str):
    """Recompute plagiarism groups server-side for a dynamic threshold slider.

    Why: Uses Graph + DFS on cached PairResults in O(V + E) without re-scanning.
    Time complexity: O(P + V + E).
    """
    run_data = load_run(run_id, runs_dir=config.RUNS_DIR)
    if run_data is None:
        return jsonify({"error": "Run not found"}), 404
    try:
        threshold = float(request.args.get("threshold", run_data["settings"]["threshold"]))
    except ValueError:
        return jsonify({"error": "Invalid threshold"}), 400
    if math.isnan(threshold) or math.isinf(threshold) or not (0.0 <= threshold <= 100.0):
        return jsonify({"error": "Threshold must be between 0 and 100."}), 400
    language = request.args.get("language") or None
    if language == "ALL":
        language = None
    updated = recompute_groups_for_threshold(run_data, threshold, language=language)
    return jsonify(updated)


@app.route("/export/<run_id>.csv", methods=["GET"])
def export_csv(run_id: str):
    """Download ranked similarity results as a CSV file.

    Why: Lets instructors archive or filter results in spreadsheet tools.
    Time complexity: O(P).
    """
    run_data = load_run(run_id, runs_dir=config.RUNS_DIR)
    if run_data is None:
        abort(404)
    csv_text = export_pairs_csv(run_data)
    return Response(
        csv_text,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="codesleuth_{run_id}.csv"'},
    )


if __name__ == "__main__":
    os.makedirs(config.RUNS_DIR, exist_ok=True)
    app.run(host="127.0.0.1", port=5000, debug=False)
