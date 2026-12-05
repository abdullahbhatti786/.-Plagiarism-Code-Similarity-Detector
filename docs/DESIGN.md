# CodeSleuth — Design Decisions & Implementation Log

> This document is updated continuously at every phase of development. It records **what was implemented**, **why each architectural or algorithmic choice was made**, and **how every requirement and edge case was handled**.

---

## Phase 0 — Project Setup & Configuration

### Implemented Files
- `codesleuth/requirements.txt` — pinned `Flask>=3.0.0` and `pytest>=8.0.0` (only allowed third-party dependencies).
- `codesleuth/.gitignore` — excludes Python caches, virtual environments, OS metadata, and generated scan outputs under `runs/` while keeping `runs/.gitkeep`.
- `codesleuth/config.py` — single source of truth for all algorithm constants, upload limits, and `get_risk_level(score)`.
- `codesleuth/README.md` — initial project skeleton.
- `codesleuth/engine/__init__.py`, `codesleuth/tests/__init__.py`, `codesleuth/runs/.gitkeep`.
- `codesleuth/ui_design/` — extracted Google Stitch UI exports (`codesleuth_design_system.md` + 7 HTML screens) for Phase 6 template conversion.

### Decisions Made in Phase 0
1. **Rabin-Karp `BASE` and `MODULUS` values (`BASE = 1_000_003`, `MODULUS = 1_000_000_007`):**
   - Cleaned tokens are mapped to integer IDs in a shared vocabulary. Using a prime `BASE` larger than any realistic vocabulary size avoids token IDs wrapping modulo `BASE` and colliding unnecessarily before `MODULUS` reduction.
   - `1_000_000_007` is a standard large 30-bit prime; Python integers have arbitrary precision, so intermediate products `(old_hash - first * BASE^(k-1)) * BASE + new` never overflow.
2. **Centralized Risk Mapping (`get_risk_level` in `config.py`):**
   - Put `RISK_THRESHOLDS` (`High >= 75`, `Medium >= 55`, `Low >= 35`, else `None`) and `get_risk_level()` in `config.py` so CLI, scoring, and Flask UI always agree on risk labels.
3. **Upload & Safety Constants in `config.py`:**
   - Enforced `MAX_UPLOAD_FILES = 200` and `MAX_FILE_SIZE_BYTES = 5 MB` in configuration, plus `MAX_TOTAL_UPLOAD_BYTES = 100 MB` as a zip-bomb safeguard.
4. **Offline-first UI Strategy:**
   - Observed that the Stitch exports in `ui_design/` load Tailwind, Google Fonts, and Lucide from external CDNs. Decided that Phase 6 will convert those layouts into self-contained Jinja templates backed by local CSS, vanilla JS, and inline SVG icons so the app works 100% offline.

---

## Phase 1 — File Loader & Normalizer

### Implemented Files
- `engine/file_loader.py` — `Submission` dataclass, `FileLoadError`, `decode_bytes`, `sanitize_filename`, `is_safe_zip_member`, `is_ignored_path`, `make_unique_id`, `load_from_zip_bytes`, `load_from_folder`, `load_single_file`, `load_from_path`, `load_uploaded_items`.
- `engine/normalizer.py` — `CleanedToken`, `CleanedLine`, `NormalizedFile`, `COMMON_BUILTINS`, `normalize_submission`, `build_shared_vocabulary`, `normalize_all`, stdlib `tokenize` path + regex fallback.
- `tests/test_file_loader.py` (8 tests) and `tests/test_normalizer.py` (6 tests) — all 14 passed.

### Decisions Made in Phase 1
1. **Zip-slip & Zip-bomb Protections:**
   - `is_safe_zip_member` rejects null bytes, absolute paths, Windows drive letters, and any `..` segment before touching any archive content.
   - `load_from_zip_bytes` enforces `MAX_UPLOAD_FILES` (200), `MAX_FILE_SIZE_BYTES` (5 MB per file, verified both on ZIP header and actual read bytes), and `MAX_TOTAL_UPLOAD_BYTES` (100 MB).
2. **Duplicate Filenames:**
   - Student IDs use the sanitized stem (`s01_ali.py` -> `s01_ali`). If two uploaded folders contain the same filename, `make_unique_id` appends `_2`, `_3`, etc.
3. **Docstring Removal without AST Execution:**
   - Standalone `STRING` tokens at statement start (`at_statement_start` and `paren_depth == 0`) followed immediately by `NEWLINE`, `DEDENT`, or EOF are treated as docstrings and stripped; strings inside expressions (`msg = "hi"`) become `STR`.
4. **Excluding `INDENT`/`DEDENT` from `cleaned_lines` while keeping them in `tokens`:**
   - `cleaned_tokens` retains `INDENT` and `DEDENT` for structural Rabin-Karp k-grams.
   - However, when building `cleaned_lines` for LCS, `INDENT`/`DEDENT` are excluded from the per-line string because inserting a filler line at the start of a block shifts the `INDENT` token onto the filler line and would otherwise break the LCS match on the real code line right below it.
5. **Deterministic Line Hashing & 1-based Vocabulary IDs:**
   - Used a fixed polynomial hash (`base=131`, `mod=MODULUS`) for `CleanedLine.line_hash` instead of Python's randomized `hash()` so results and tests are 100% reproducible across runs.
   - Shared vocabulary IDs start at `1` (never `0`) so leading tokens in a rolling-hash window always contribute a non-zero value.

---

## Phase 2 — Rabin-Karp & Inverted Fingerprint Index

### Implemented Files
- `engine/rabin_karp.py` — `rabin_karp_search(pattern, text)` and `rolling_kgram_hashes(token_ints, k)` with worked numeric example in the docstring.
- `engine/fingerprint_index.py` — `FingerprintIndex` dataclass and `build_fingerprint_index(...)`.
- `tests/test_rabin_karp.py` (4 tests, including 200 randomized naive comparisons and forced-collision checks) and `tests/test_fingerprint_index.py` (3 tests) — all 21 tests passed.

### Decisions Made in Phase 2
1. **Collision-Safe Template & Pair Verification:**
   - Template filtering does not blindly delete by hash alone: it stores the exact template `k`-token tuples per hash and removes only student positions whose actual `k`-gram matches a template `k`-gram.
   - `FingerprintIndex.get_shared_matches(file_a, file_b)` verifies `tokens_a[pa:pa+k] == tokens_b[pb:pb+k]` before recording a match, guaranteeing hash collisions cannot inflate scores.
2. **Position Cap (`MAX_POSITIONS_PER_HASH = 5`):**
   - Capped stored positions per `(hash, file)` at 5 so heavily repeated loops or boilerplate cannot create O(R²) dummy match pairs.
3. **Common-Code Filtering & Rarity Weighting:**
   - Hashes with `df / N > COMMON_RATIO` (0.5) are dropped whenever `N >= 5` so standard expected solutions across most of the class do not trigger false alarms.
   - Remaining hashes receive IDF-style weight `1 + ln(N / df)`, and each file's total weight is the sum of weights of its distinct surviving hashes so `shared_weight / min(total_A, total_B)` stays bounded in `[0, 1]`.

---

## Phase 3 — LCS, Pair Scoring & Matching Blocks

### Implemented Files
- `engine/lcs.py` — `lcs_length(seq_a, seq_b)` (2-row DP, `O(min(n, m))` space) and `lcs_backtrack(seq_a, seq_b)`.
- `engine/scoring.py` — `MatchingBlock`, `PairResult`, `extract_matching_blocks`, `score_all_pairs`, `_filter_template_lines`, `_build_why_flagged`.
- `tests/test_lcs.py` (3 tests) and `tests/test_scoring.py` (3 tests) — all 27 tests passed.

### Decisions Made in Phase 3
1. **Two-Row LCS with Shorter-Sequence Row Sizing:**
   - `lcs_length` swaps `seq_a` and `seq_b` if `len(seq_a) < len(seq_b)` so the two DP arrays always have length `min(n, m) + 1`.
2. **Template Line Subtraction in LCS:**
   - When an optional starter template is provided, `score_all_pairs` subtracts up to the template's occurrence count for cleaned lines with `>= 2` tokens before computing LCS, so starter function headers do not artificially boost LCS between independent students.
3. **Matching-Block Extraction & `DEDENT` Line Guard:**
   - Shared `(posA, posB)` k-gram hits are grouped along diagonals (`posA - posB == constant`), merged into consecutive token spans, mapped to original 1-based line ranges (ignoring trailing `DEDENT` tokens whose line number in Python `tokenize` points to the following statement), merged if adjacent/overlapping, and filtered by `MIN_BLOCK_LINES = 2`.
4. **Short-File Guard (`MIN_TOKENS = 30`):**
   - Files with fewer than 30 normalized tokens are marked `"Not enough data"` and never receive a numeric similarity flag.

---

## Phase 4 — Graph & Plagiarism Group Clustering

### Implemented Files
- `engine/graph_cluster.py` — `Graph` class (adjacency lists), `connected_components_dfs` (explicit list stack, no recursion), `connected_components_bfs` (`collections.deque`), `PlagiarismGroup`, `build_similarity_graph`, and `find_plagiarism_groups`.
- `tests/test_graph_cluster.py` (3 tests, including 100 random graphs comparing DFS and BFS) — all 30 tests passed.

### Decisions Made in Phase 4
1. **Explicit-Stack DFS + Deque BFS Parity:**
   - Avoided recursive DFS so deep copying chains cannot trigger `RecursionError`. Both DFS and BFS iterate sorted node keys and sort each discovered component for deterministic output.
2. **Minimum Group Size = 2:**
   - Singletons (`size == 1`) are filtered out of `PlagiarismGroup` results so isolated honest students are never shown as a "group".
3. **Lightweight Live Regrouping:**
   - `build_similarity_graph` only consumes precomputed `PairResult` objects, allowing the web UI's live threshold slider to recompute clusters in `O(V + E)` without re-running tokenization or LCS.

---

## Phase 5 — Report Pipeline, CLI & Sample Dataset

### Implemented Files
- `engine/report.py` — `analyze_submissions`, `build_heatmap_order`, `recompute_groups_for_threshold`, `save_run`, `load_run`, `export_pairs_csv`.
- `cli.py` — `argparse` CLI (`python cli.py <folder_or_zip> [--template file] [--threshold 55] [--k 7] [--ignore-imports]`) and `format_cli_report`.
- `sample_data/generate_samples.py` — generates `template.py` and 12 realistic student submissions (`s01_ali.py`..`s12_danish.py`), plus `sample_data/EXPECTED.md`.
- `tests/test_integration.py` (2 end-to-end tests on `sample_data` and `cli.py`) + extra block-merging regression test in `tests/test_scoring.py`.

### Decisions & Bug Fixes Made in Phase 5
1. **Both-Interval Overlap Check in `extract_matching_blocks`:**
   - During CLI testing on `sample_data`, noticed `s01_ali` vs `s04_ayesha` reported an inflated `MaxBlk` of 58 lines because block merging only checked `blk.b_start <= prev.b_end + 1`. When two matches near the same line of A pointed to distant lines of B (e.g., line 65 then line 9), merging stretched B across `[9, 66]`.
   - Fixed by requiring full 2D interval overlap/adjacency in both A and B (`blk.a_start <= prev.a_end + 1 and prev.a_start <= blk.a_end + 1 and blk.b_start <= prev.b_end + 1 and prev.b_start <= blk.b_end + 1`).
2. **Excluding `generate_samples.py` from Folder Scans:**
   - Added `IGNORED_FILENAMES = {"generate_samples.py"}` in `config.py` so running `python cli.py sample_data` scans only the 12 student submissions rather than indexing the generator script itself.
3. **DFS vs BFS Consistency Assertion:**
   - `analyze_submissions` runs both `connected_components_dfs` and `connected_components_bfs` and asserts they produce identical component sets.
4. **Heatmap Clustering Order:**
   - `build_heatmap_order` places plagiarism group members consecutively first, followed by ungrouped students in alphabetical order, so suspicious rings appear as crisp dark squares along the diagonal.

---

## Phase 6 — Flask Web Application & Offline UI

### Implemented Files
- `app.py` — Flask routes (`GET /`, `POST /analyze`, `GET /results/<run_id>`, `GET /pair/<run_id>/<a>/<b>`, `GET /api/run/<run_id>`, `GET /api/run/<run_id>/groups`, `GET /export/<run_id>.csv`) plus `413` upload-size error handler.
- `templates/base.html`, `templates/index.html`, `templates/results.html`, `templates/pair.html` — Jinja2 templates derived from the `ui_design/` Stitch design system (`#F8FAFC` canvas, `#4F46E5` primary indigo, `12px` card radius, risk color badges with text labels, permanent `"Similarity is evidence, not proof"` pill).
- `static/css/style.css` — 100% self-contained stylesheet (system sans + monospace font stacks, no external CDNs).
- `static/js/upload.js` — drag-and-drop file collection via `DataTransfer`, individual file removal, template picker, `k` stepper, and animated 5-step analyzing overlay.
- `static/js/results.js` — search/filter/sort/paginate ranked table, CSS-grid similarity heatmap with hover tooltip, inline `<svg>` cluster network graph, and debounced live threshold slider calling `/api/run/<run_id>/groups`.
- `static/js/pair.js` — block jump chips, synchronized dual-pane scrolling, and raw vs. cleaned code view toggle.
- `tests/test_web_app.py` — end-to-end Flask test suite verifying offline compliance, validation errors, all routes, CSV export, live threshold API, and HTML XSS escaping.

### Decisions Made in Phase 6
1. **Zero-CDN Offline Architecture:**
   - Removed all Tailwind CDN, Google Fonts, and Lucide CDN references present in `ui_design/` and replaced them with local CSS, inline SVGs, and vanilla DOM rendering.
2. **XSS-Safe Rendering Everywhere:**
   - All student code and filenames in Jinja templates rely on Jinja autoescaping (never `| safe`), and all dynamic DOM/SVG updates in `results.js` and `upload.js` use `.textContent` rather than `.innerHTML`.
3. **Post/Redirect/Get with Persistent JSON Runs:**
   - `/analyze` saves results under `runs/<run_id>/result.json` (where `run_id` is alphanumeric `uuid4().hex[:12]` validated by `load_run`) and redirects to `/results/<run_id>`, preventing accidental duplicate POSTs on refresh.

---

## Phase 7 — Documentation & End-to-End Verification

### Implemented Files
- `README.md` — full setup, web app, CLI, test, and project structure guide.
- `docs/ALGORITHMS.md` — beginner-friendly algorithm explanations with worked Rabin-Karp and LCS table examples and complexity analysis.
- `docs/LIMITATIONS.md` — honest technical limitations and academic integrity principles.
- `docs/VIVA_QA.md` — 25 likely viva questions with concise answers.

### Final Verification Checklist
- `python3 -m pytest -v`: verified all unit, integration, and Flask web tests pass.
- `python3 cli.py sample_data --template sample_data/template.py`: verified 12 student files, 2 plagiarism groups (`{s01_ali, s02_sara, s03_hamza}` and `{s06_noor, s07_usman, s08_zain}`), `s10_omar` as `Not enough data`, and `s12_danish` vs `s04_ayesha` as the `Low` (`51.5%`) known hard case.
- Live Flask server check (`python3 app.py`): started server and tested every route (`GET /`, `POST /analyze`, `GET /results/<run_id>`, `GET /pair/<run_id>/<a>/<b>`, `GET /api/run/<run_id>`, `GET /api/run/<run_id>/groups`, `GET /export/<run_id>.csv`) with `sample_data`.

---

## Post-Build Fixes (Fixes 1–5)

### Implemented Changes & Decisions
1. **Mass Similarity Alert (`config.py`, `engine/fingerprint_index.py`, `engine/report.py`, `cli.py`, `templates/results.html`):**
   - Added `COMMON_ALERT_MIN_FILES = 3` and `MASS_SIMILARITY_RATIO = 0.90`.
   - Before common-code filtering removes hashes with `df / N > COMMON_RATIO`, `_detect_mass_similarity_alerts` checks the unfiltered (post-template) index for files with `>= MIN_TOKENS` where `>= 90%` of distinct fingerprints appear in at least `COMMON_ALERT_MIN_FILES` other files and are suppressed by `COMMON_RATIO`.
   - Candidate files are clustered using collision-verified unfiltered pairwise overlap (`>= 0.85`) and iterative DFS. Clusters exceeding `COMMON_RATIO` emit a `"Mass similarity alert"` banner in both the CLI and `results.html`, without adding them to normal groups unless they already qualify.
   - Added `sample_data_mass_copy/` (6 copies + 4 independent files) in `sample_data/generate_samples.py` and documented it in `sample_data/EXPECTED.md` without mixing it into `sample_data/`.
2. **Template Auto-Detection (`engine/file_loader.py`, `README.md`):**
   - Added `_auto_detect_template` so when no explicit template is supplied and a folder, ZIP, or upload includes `template.py` or `starter.py` (case-insensitive), it is automatically used as the template, excluded from student submissions, and reported via `warnings`.
3. **Strict Input Validation (`app.py`, `cli.py`, `templates/index.html`, `static/js/upload.js`):**
   - `/analyze` and `/api/run/<run_id>/groups` reject out-of-range `threshold` (`< 0`, `> 100`, `NaN`/`Inf`) with HTTP `400`, and `/analyze` + `cli.py` + UI enforce `k` within `3..15`.
4. **Documentation & Cleanup (`docs/LIMITATIONS.md`, `docs/VIVA_QA.md`, `.gitignore`, `runs/`):**
   - Documented the >50% common-code vs. mass-copying trade-off in `LIMITATIONS.md` and `VIVA_QA.md`.
   - Added `sample_data.zip` to `.gitignore` alongside `runs/*`, `__pycache__/`, `.pytest_cache/`, and `.DS_Store`, and cleaned generated files from `runs/`.
5. **Group Graph SVG Label Polish (`static/js/results.js`):**
   - Positioned 2-node groups horizontally so full filenames never sit over vertical edges, placed top-half node labels above their circles, truncated inner node badges to short prefixes (`s01`, `s07`, etc.) so they fit inside circles, and added white pill backgrounds behind edge similarity percentages.
6. **Homepage Toggle Alignment Fix (`static/css/style.css`):**
   - Visual inspection via Chrome DevTools screenshot showed `.setting-item label` (`justify-content: space-between`) was overriding `.toggle-label`, pushing the `Ignore import lines` checkbox away from its text. Added `.setting-item label.toggle-label` with `justify-content: flex-start; margin-bottom: 0;`.

---

## Multi-Language Extension (Phases 0–7)

### Architecture & Module Changes
1. **Language Registry (`engine/languages.py` & `config.py`):**
   - Split processing into two clean stages per `LanguageSpec`: **Extractor** (`raw bytes -> ExtractedContent(raw_text, lines, metadata)`) and **Normalizer** (`Submission -> NormalizedFile`).
   - Registered 12 extensions across 6 isolated language groups: `python` (`.py`, `.ipynb`), `cpp` (`.cpp`, `.cc`, `.cxx`, `.hpp`), `c` (`.c`, `.h`), `java` (`.java`), `javascript` (`.js`), and `text` (`.txt`, `.docx`).
   - Added `LANGUAGE_PROFILES` in `config.py` so code languages use `k=7, MIN_TOKENS=30, MIN_BLOCK_LINES=2` while prose uses `TEXT_K=5, TEXT_MIN_TOKENS=60, TEXT_MIN_BLOCK_LINES=2`.
2. **Minimal Fingerprint Index Hook (`engine/fingerprint_index.py`):**
   - Kept `engine/rabin_karp.py`, `engine/lcs.py`, `engine/scoring.py`, and `engine/graph_cluster.py` completely untouched.
   - Added only an optional `min_tokens: int = config.MIN_TOKENS` parameter to `build_fingerprint_index(...)` (threaded into `_detect_mass_similarity_alerts`) so the `"text"` group can enforce 60 content words instead of 30 without duplicating index or alert logic.
3. **Circular Import Prevention (`engine/languages.py`, `engine/file_loader.py`, `engine/normalizer.py`):**
   - Placed `FileLoadError` in `engine/languages.py` (re-exported by `engine/file_loader.py`) and guarded `Submission` type hints with `if TYPE_CHECKING:` in `normalizer.py`, `prose_normalizer.py`, and `c_like.py`.
4. **Prose Normalization Without Naive Stemming (`engine/prose_normalizer.py`):**
   - Omitted heuristic `-s` plural stripping so technical nouns ending in `s` (`class`, `analysis`, `bus`, `status`) keep exact meaning. Preserved `split_sentences` protection for abbreviations (`e.g.`, `i.e.`, `Dr.`, `Fig.`) and decimals (`3.14`).
5. **Stdlib-Only `.ipynb` and Hardened `.docx` Extractors (`engine/extractors/`):**
   - `ipynb_reader.py` parses notebook JSON statically (code cells only, drops `%` magics and `!` shell commands) and maps cells onto a virtual Python file so `.ipynb` and `.py` files can be compared inside the `"python"` group.
   - `docx_reader.py` parses `word/document.xml` using stdlib `zipfile` and `xml.etree.ElementTree`, rejecting archives exceeding `DOCX_MAX_ZIP_ENTRIES = 500`, `DOCX_MAX_XML_BYTES = 10 MB`, `DOCX_MAX_COMPRESSION_RATIO = 100`, encrypted docs, or `<!DOCTYPE` / `<!ENTITY` XML bombs.
6. **Hand-Coded Single-Pass C-Style Lexer (`engine/lexers/c_like.py`):**
   - Implemented an `O(N)` character scanner rather than complex regexes to avoid catastrophic backtracking (ReDoS), preserve accurate line numbers across multi-line `/* ... */` comments, C++ raw strings `R"delim(...)delim"`, JS `` `...${expr}...` `` templates, and JS `/regex/` literals, and fall back safely on unterminated constructs.
7. **Loader & Web/CLI Isolation (`engine/file_loader.py`, `engine/report.py`, `cli.py`, `app.py`):**
   - Generalized `_auto_detect_template` across all supported extensions for `template.*` / `starter.*`. Skipped unsupported files (e.g. `.pdf` -> `"PDF is not supported yet"`) cleanly with warnings instead of aborting scans.
   - Updated `tests/test_file_loader.py::test_ignored_paths_and_extensions` so `notes.txt` is accepted while `notes.pdf` is ignored.
3. **Post-Audit Fixes (Text Disguises, Docstrings & Dataset Expansion):**
   - **Punctuation-Independent Prose LCS (`engine/scoring.py`, `config.py`):** Replaced sentence-hash LCS for `kind == "prose"` with monotonic-deque winnowing over surviving $k$-gram hashes (`PROSE_WINNOW_WINDOW = 4`, capped via adaptive window at `PROSE_MAX_LCS_ITEMS = 600` for sub-second 20,000-word LCS) plus order-independent template/common-filtered 3-word + sentence containment (`PROSE_WEIGHT_HASH = 0.40`, `PROSE_WEIGHT_LCS = 0.20`, `PROSE_WEIGHT_CONTAIN = 0.40`), while preserving `0.60 * fp + 0.40 * lcs` untouched for all code languages and keeping `pair.html` highlighting over sentences.
   - **Full Docstring Coverage (`tests/test_docstrings.py`):** Added docstrings to all nested closures and dataclass helpers (`docx_reader.walk`, `languages._adapter`, `c_like._is_num_digit`, `MatchingBlock`, `PlagiarismGroup`) and enforced 100% AST coverage in pytest.
   - **Sample Dataset Expansion & Isolated `mass_copy/` Subfolders (`engine/file_loader.py`):** Updated `load_from_folder` to skip nested `mass_copy` subdirectories when scanning a parent folder while scanning them normally when targeted directly (`sample_data_cpp/mass_copy/`). Expanded `sample_data_cpp` (chain + unterminated fallback + `mass_copy`), `sample_data_java`, `sample_data_js` (8+ files each), and `sample_data_text` (18 files across `.txt` and styled `.docx`).

---

## Final Polish Round (Improvements 1–6)

1. **Text Evidence Blocks (`engine/scoring.py`, `app.py`, `templates/pair.html`, `static/js/pair.js`):** Added `extract_text_matching_blocks` (sentence blocks with `max_gap=1` for multi-sentence prose and `unit="word"` inline `<mark>` highlights for unpunctuated 1-sentence prose) without changing any similarity formula, score, risk, or code-mode block.
2. **Honest Scan Summary (`engine/report.py`, `templates/results.html`, `cli.py`):** Added `files_with_overlap`, `no_overlap_files`, and `short_files_count` to scan summaries and `language_summaries`, with a collapsible zero-overlap list on `results.html`.
3. **Template-in-Both-Boxes Deduplication (`engine/file_loader.py`):** Updated `_auto_detect_template` so an explicit template matching both basename and content of an uploaded student item excludes the duplicate from `submissions` with a clear warning.
4. **Mass-Similarity Alert in CSV (`engine/report.py`):** Appended a `MASS SIMILARITY ALERT` section to `export_pairs_csv` only when `mass_similarity_alerts` is non-empty, leaving normal CSVs byte-identical.
5. **Documentation Honesty & Submission Packager (`docs/*`, `README.md`, `tools/make_submission_zip.py`):** Documented all measured limits and `ignore_imports=auto` defaults, added 6 Q&As to `VIVA_QA.md`, and added a stdlib-only submission zip builder.







