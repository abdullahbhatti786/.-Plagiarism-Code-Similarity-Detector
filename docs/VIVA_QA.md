# CodeSleuth — Viva Questions & Answers (25 Questions)

### 1. Why did you choose Rabin-Karp instead of comparing strings directly?
Comparing every pair line-by-line or character-by-character takes quadratic time across large files and fails if functions are reordered. Rabin-Karp hashes every $k$-token window in $O(n)$ using a rolling hash and inserts those hashes into an inverted index, making function reordering easy to detect.

### 2. How does the Rabin-Karp rolling hash achieve $O(n)$ instead of $O(n \cdot k)$?
Instead of recomputing the hash of all $k$ tokens at every index, it subtracts the outgoing leftmost token weighted by $B^{k-1}$, multiplies by $B$, and adds the incoming rightmost token—all modulo $M$ in $O(1)$ per step.

### 3. What is a hash collision, and how does CodeSleuth prevent false matches from collisions?
A collision happens when two different $k$-grams produce the same integer hash modulo $M$. CodeSleuth verifies exact equality of the actual $k$-token slices whenever hashes match (in both `rabin_karp_search` and `FingerprintIndex.get_shared_matches`), so collisions never inflate scores.

### 4. Why use `BASE = 1_000_003` and `MODULUS = 1_000_000_007`?
`BASE` is a prime larger than any expected cleaned-token vocabulary size so distinct token IDs don't wrap into each other, and `MODULUS` is a large 30-bit prime that spreads hashes evenly while keeping arithmetic fast.

### 5. Why normalize code before fingerprinting?
Because students often disguise copied code by renaming variables/functions, rewriting comments, or changing blank lines. Normalization replaces identifiers with `ID`, numbers with `NUM`, and strings with `STR`, making cosmetic disguises produce identical tokens.

### 6. Why keep keywords (`for`, `if`, `return`) and built-ins (`len`, `range`) during normalization?
Keywords and core built-ins capture the program's control-flow and logic. If we replaced keywords with `ID` too, almost every Python program would look like meaningless noise and cause massive false positives.

### 7. Why keep `INDENT` and `DEDENT` in the token stream?
In Python, indentation defines block boundaries (which lines sit inside a loop or `if`). Keeping `INDENT`/`DEDENT` preserves structural nesting in $k$-grams.

### 8. Why exclude `INDENT` and `DEDENT` from `cleaned_lines` used for LCS?
Because Python's `tokenize` attaches `INDENT` to the first line inside a block. If a student inserts a filler line at the top of a function, `INDENT` moves to the filler line and would break the LCS line match on the real code line right after it.

### 9. What happens if a student submits a file with a `SyntaxError` or `IndentationError`?
`tokenize.generate_tokens` raises `TokenError` or `IndentationError`. CodeSleuth catches it, falls back to a regex tokenizer (`_tokenize_fallback`), marks the file `"fallback"`, and continues without crashing.

### 10. Why build an inverted index instead of comparing all $\binom{N}{2}$ pairs blindly?
The inverted index (`hash -> {file_id: [positions]}`) lets us immediately see which pairs share at least one non-common fingerprint. Pairs that share zero fingerprints are never even passed to LCS.

### 11. Why ignore fingerprints with $df / N > 0.5$ when $N \ge 5$?
If more than half the class wrote the same $k$-gram, it is almost certainly the expected textbook solution or required boilerplate—not copying. Ignoring it prevents false accusations on standard tasks.

### 12. Why skip common-code filtering when fewer than 5 files are uploaded?
With only 2 or 3 files, two students copying each other already have $df / N \ge 2/3 > 0.5$. Filtering at $N < 5$ would accidentally erase the actual plagiarism!

### 13. Explain the rarity weight formula $1 + \ln(N / df)$.
It is an IDF-style weight: when $df$ is small (e.g., 2 students out of 30 share a block), $N / df$ is large so the weight is high. When many students share a block, $N / df$ shrinks toward 1 and $\ln(N/df)$ shrinks toward 0.

### 14. Why cap repeated positions per hash per file at 5?
A file with 100 identical lines (like `x = 0`) would otherwise generate $100 \times 100 = 10{,}000$ match pairs in block extraction. Capping positions at 5 prevents degenerate blowups.

### 15. Why combine Rabin-Karp (60%) and LCS (40%) instead of using only one?
Rabin-Karp handles reordered functions well (since $k$-grams are order-independent) but weakens if filler lines break $k$-grams. LCS handles inserted filler lines well (by skipping them) but drops if functions are reordered. Together they cover both disguises.

### 16. Why do we prefilter (`PREFILTER = 0.10`) before running LCS?
LCS costs $O(n \cdot m)$ time per pair. If two files share almost no fingerprints (<10%), running DP LCS on them wastes time on clearly unrelated submissions.

### 17. How did you optimize LCS space complexity from $O(n \cdot m)$ to $O(\min(n, m))$?
Each DP row only reads the row immediately above it. Keeping two 1D lists (`prev_row`, `curr_row`) of length $\min(n, m) + 1$ and swapping references produces the exact same LCS length with a fraction of the memory.

### 18. Why is `s10_omar` labeled `"Not enough data"`?
Files with fewer than `MIN_TOKENS = 30` cleaned tokens are too tiny to judge fairly—two 3-line programs can look 100% similar by pure chance.

### 19. How do you extract matching line blocks from `(posA, posB)` k-gram matches?
We group matches by diagonal (`posA - posB = constant`), merge consecutive/overlapping matches along each diagonal into token spans, map tokens back to 1-based original line numbers, merge overlapping 2D line intervals, and drop blocks shorter than 2 lines.

### 20. Why model students as a graph with an adjacency list?
Most pairs in a class are unrelated, so the similarity graph is sparse. An adjacency list uses $O(V + E)$ memory instead of $O(V^2)$ for an adjacency matrix, and lets us find copying rings as connected components.

### 21. Why use iterative DFS (explicit stack) instead of recursive DFS?
Python's default recursion limit is ~1000 frames. Iterative DFS using a `list` stack avoids `RecursionError` on large chains while keeping $O(V + E)$ time complexity.

### 22. What is the difference between DFS and BFS here, and why implement both?
Both visit every node reachable from a starting node and therefore find the exact same connected components in $O(V + E)$ time. DFS uses a LIFO stack (going deep first); BFS uses a FIFO `collections.deque` (going level-by-level). Implementing both lets us cross-verify them on 100 random graphs.

### 23. Why is the live threshold slider on the Results page so fast?
Moving the threshold slider does not re-run tokenization, Rabin-Karp, or LCS. The server simply filters the already-computed `PairResult` list and rebuilds the graph components in $O(V + E)$ time.

### 24. How does CodeSleuth protect against malicious uploads?
1. Never executes student code (`tokenize` reads text only).
2. Blocks zip-slip paths (`../`, absolute paths) and zip bombs (size & 200-file caps).
3. HTML-escapes all displayed student code and filenames so `<script>` tags cannot execute in the browser.

### 25. What is a known limitation of CodeSleuth?
Rewriting `for` loops into `while` loops (`s12_danish` vs `s04_ayesha`) changes control-flow keywords and index updates, lowering fingerprint similarity so it is only partially detected (`Low`) rather than `High`. Deep semantic rewrites also escape token-level detection.

### 26. What happens if more than 50% of the class copies the exact same code, and what is the trade-off?
If more than 50 percent of the class submits the same code, the common-code filter treats it as the expected solution. The mass similarity alert exists to catch this case, but a human must investigate. This reflects a real trade-off between **false accusations** and **missed mass copying**: keeping the >50% filter stops CodeSleuth from falsely accusing honest students on easy tasks where everyone writes the same standard code, while the unfiltered Mass Similarity Alert catches cases where 90%+ of a file's fingerprints match across several nearly identical submissions so the instructor can inspect them manually.

### 27. How does CodeSleuth add new file types without breaking the core DSA engine?
`engine/languages.py` decouples **Extractors** (`bytes -> ExtractedContent`) and **Normalizers** (`Submission -> NormalizedFile`) from the engine. Every normalizer outputs the exact same `NormalizedFile(tokens, cleaned_lines)` structure, so Rabin-Karp, the inverted index, two-row LCS, scoring, and DFS/BFS graph clustering run unmodified per language group.

### 28. Why are `.py` and `.ipynb` placed in the same `"python"` group, and `.txt` and `.docx` in the `"text"` group?
Instructors frequently receive mixed cohorts where one student submits a Jupyter notebook `.ipynb` and another copies its logic into a `.py` script (or exports an essay from Word `.docx` vs `.txt`). Putting compatible formats in the same language group lets CodeSleuth catch cross-format copying directly.

### 29. Why does CodeSleuth never compare `.py` files against `.cpp` files?
Token vocabularies and syntax structures differ fundamentally across languages (Python uses `INDENT`/`DEDENT` and `def`, whereas C++ uses `{`/`}`, semicolons, and `int`/`void`). Partitioning submissions by `language` in `engine/report.py` before building the shared vocabulary and fingerprint index keeps `total_possible_pairs`, heatmaps, and graphs strictly same-language.

### 30. Is it safe to parse `.ipynb` files without `nbformat` or executing cells?
Yes. `.ipynb` files are standard JSON documents. `engine/extractors/ipynb_reader.py` calls stdlib `json.loads()` only, extracts code cells (handling both `str` and `list[str]` sources), drops `%` magics and `!` shell commands, ignores markdown/outputs, and never starts a kernel or evaluates code.

### 31. How do you extract `.docx` text using only Python's standard library?
A `.docx` file is a ZIP archive containing XML files. `engine/extractors/docx_reader.py` opens the archive with `zipfile.ZipFile`, validates security bounds, parses `word/document.xml` via `xml.etree.ElementTree`, and walks `<w:p>` paragraphs and `<w:tbl>` tables in order while converting `<w:tab/>` and `<w:br/>` cleanly.

### 32. What security checks protect `.docx` extraction against zip bombs and XXE/XML bombs?
Before reading XML text, `docx_reader.py` verifies valid ZIP magic/structure, rejects archives with `> 500` entries, blocks encrypted files, enforces uncompressed `word/document.xml <= 10 MB` and compression ratio `<= 100:1`, reads at most capped bytes, and scans the XML prolog to reject `<!DOCTYPE` or `<!ENTITY` declarations (billion-laughs defense).

### 33. Why did you write a hand-coded single-pass scanner (`c_like.py`) instead of regexes for C++, C, Java, and JavaScript?
Complex backtracking regexes for multi-line comments, nested template literals, and strings risk catastrophic backtracking (ReDoS) and lose track of line numbers. A single left-to-right `O(N)` character loop handles comments, C++ raw strings `R"delim(...)delim"`, JS `` `...${...}...` `` literals, and line numbers deterministically and never crashes on syntax errors.

### 34. How does `c_like.py` distinguish a JavaScript regex literal `/abc/g` from division `a / b`?
It inspects the preceding significant token: `/` after operators (`=`, `(`, `[`, `,`, `:`, `return`, etc.) attempts a same-line regex scan (respecting `[...]` character classes and `\` escapes); if no unescaped closing `/` appears on that line, it falls back cleanly to treating `/` as division.

### 35. Why do `.txt` and `.docx` files use `k = 5` and `MIN_TOKENS = 60` instead of code's `k = 7` and `30`?
Code contains short structural tokens (`(`, `)`, `:`, `=`, `ID`), so 7 tokens span roughly 1–2 lines and 30 tokens is a small function. Prose strips stopwords and keeps meaningful content words, so a 5-word shingle spans roughly half a clause/sentence and 60 content words (~100–120 raw words) avoids false matches on short notes.

### 36. How does the prose sentence splitter avoid breaking on `Dr.` or `3.14`?
`split_sentences` scans punctuation (`.`, `!`, `?`) sequentially rather than splitting naively on `.`, refusing to split when digits flank the period (`3.14`) or when the word before the period matches a known abbreviation list (`dr`, `mr`, `prof`, `e.g`, `i.e`, `fig`, `vs`, `etc`).

### 37. Why does prose normalization drop `References` / `Bibliography` sections and stopwords?
Two honest essays on the same assignment often cite the same textbook (`Cormen et al.`) and share filler words (`the`, `is`, `in`, `and`). Dropping English stopwords (`~150` words) and everything at/after a `References` / `Bibliography` / `Works Cited` heading focuses similarity on original prose content.

### 38. Why did you keep `engine/rabin_karp.py` and `engine/lcs.py` untouched when adding 11 new extensions?
Both algorithms work over abstract sequences of integers (`token_ints` for Rabin-Karp, `line_hash` ints for LCS). Because every language normalizer outputs `CleanedToken` and `CleanedLine` objects with 1-based unit numbers (lines or sentences), the core DSA algorithms remain 100% language-agnostic.

### 39. What happens if a user uploads an unsupported `.pdf` file alongside `.py` files?
`file_loader.py` checks extensions against `engine/languages.py` (`REGISTRY`), sees `.pdf`, records the warning `"<filename>: PDF is not supported yet."`, skips the file cleanly, and continues scanning all valid submissions instead of failing the upload.

### 40. Why does the web UI still highlight side-by-side correctly for `.ipynb`, `.txt`, and `.docx`?
Because extractors define the exact display units shown in `pair.html`: `.ipynb` produces a virtual Python file whose lines align 1-to-1 with `tokens`, while `.txt`/`.docx` split into 1-based sentences (`unit_label="sentences"`) stored as `lines` so `CleanedToken.line` and `MatchingBlock` ranges highlight the exact matching sentences.

### 41. Why did `test_sample_data_notebooks` behave unexpectedly when it had only 3 copies, 1 independent notebook, and 1 markdown-only notebook?
A markdown-only notebook extracts 0 code cells (`0` tokens, labeled `"Not enough data"`), yet still counted toward `N = 5` files in the batch (`common_threshold = ceil(0.60 * 5) = 3`), causing all shared k-grams from the 3 copies to be filtered as "common" while `4` eligible non-empty files stayed below the 5-file mass-alert threshold. Documenting this trade-off transparently helps instructors avoid tiny mixed cohorts with empty notebooks.

### 42. Why did replacing full stops used to lower the text score, and how did you fix it?
Previously, `score_all_pairs` ran LCS on sentence hashes (`cleaned_lines`), so replacing `.` with `,` turned a 10-sentence essay into 1 giant line, collapsing `lcs_score` from `100%` to `0%` and final score from `100%` to `60%`. We fixed prose (`kind == "prose"`) by computing ordered LCS over **winnowed content-word $k$-gram hashes** (punctuation-independent) and adding **normalized chunk containment**, lifting comma/uppercase disguises to `100.0%` while keeping code scoring (`0.6 * fp + 0.4 * lcs`) untouched.

### 43. What is Winnowing and why use a monotonic deque for it?
Winnowing slides a window of size $W$ over surviving word $k$-gram hashes and picks the minimum hash in each window (emitting only when the selected position changes). Using a monotonic `collections.deque` computes all winnowed anchors in $O(N)$ time, guarantees local insertions do not shift distant anchors, and removes dependence on punctuation.

### 44. How does prose scoring stay fast on 20,000-word essays when LCS is $O(n \cdot m)$?
`_build_prose_order_anchors` scales the winnowing window $W = \max(4, \lfloor 2N / 600 \rfloor)$ on very long prose submissions so the winnowed anchor sequence stays near $\le 600$ items, keeping 20,000-word pair comparison under ~1–2 seconds instead of minutes.

### 45. Why did shuffling sentences drop text similarity earlier, and how does chunk containment catch it?
Shuffling 10 sentences broke cross-sentence 5-word shingles (`fp = 59.9%`) and order (`LCS` ~34–40%), dropping final score to `51.9%`. Adding order-independent chunk containment (`40%` weight: max of filtered 3-word chunk overlap and filtered sentence-unit overlap) raised shuffled-sentence detection to `70.7% Medium`.

### 46. Why doesn't chunk containment inflate false positives on honest essays about the same topic?
Both 3-word chunks and sentence units pass through template subtraction and `COMMON_RATIO` (`> 50%` across cohorts $\ge 5$ files), and `score_all_pairs` skips containment/LCS whenever $k=5$ fingerprint overlap falls below `PREFILTER = 0.10`. Verified: 5 distinct sorting essays scored `0%` with `0` groups.

### 47. Does changing text scoring affect Python, C++, C, Java, or JavaScript scores?
No. All code-mode groups (`kind == "code"`) still execute the exact original `cleaned_lines` LCS and `0.60 * fp + 0.40 * lcs` formula, verified by byte-identical Python CLI output against `audit/baseline_python.txt`.

### 48. Why do `.docx` bold headings, fonts, and numeric tables not reduce similarity against `.txt`?
`extract_docx` walks XML text nodes (`w:t`) stripping visual styling tags (`w:b`, `w:rFonts`, `Heading1`), and prose normalization normalizes numbers to `NUM` without creating spurious multi-word k-grams from short table cells (`t01_ali.txt` vs styled `t02_sara.docx` = `100.0%`).

### 49. How does CodeSleuth guarantee every function stays documented going forward?
`tests/test_docstrings.py` parses `config.py`, `app.py`, `cli.py`, and every file under `engine/` with Python's `ast` module and fails `pytest` if any function, method, property, or nested helper lacks a docstring.

### 50. How do evidence blocks work when a copied essay has all periods replaced with commas or filler sentences inserted?
`extract_text_matching_blocks` in `engine/scoring.py` combines Rabin-Karp $k=5$ matches with shared 3-word chunks. For multi-sentence essays, it maps matches to 1-based sentences and merges across a 1-sentence filler gap (`max_gap=1`). When either file is 1 giant sentence (such as comma-replaced prose), it emits word-range blocks (`unit="word"`) highlighted inline with `<mark>` tags and `Words X-Y` jump chips in `pair.html`.

### 51. Why does the results summary separately report "files with overlap" and "zero non-template overlap"?
In a 10-file scan where 6 files are identical mass copies, `COMMON_RATIO` suppresses their shared hashes, leaving `0` flagged pairs even though 4 independent files have small overlap and 6 have zero remaining overlap. Reporting both counts and listing the zero-overlap filenames prevents instructors from misreading a low-flagged summary as "everyone is clean."

### 52. What happens if an instructor selects a whole folder (including `template.py`) in the submissions box AND also attaches `template.py` in the template box?
`_auto_detect_template` in `engine/file_loader.py` checks loaded submissions when an explicit template is supplied: any submission whose basename and raw text match the uploaded template is excluded from the student count with a warning, preventing inflated counts (`13` vs `12`) while keeping any differently named student file that happens to copy the template.

### 53. How are mass-similarity alerts included in JSON and CSV exports without breaking normal scans?
`/api/run/<id>` includes `mass_similarity_alerts` directly, and `export_pairs_csv` appends a `MASS SIMILARITY ALERT` section at the bottom of the CSV only when `mass_similarity_alerts` is non-empty, keeping all normal CSV exports byte-identical.

### 54. Why does `ignore_imports` default to `auto` instead of always `True` or always `False`?
C++, C, Java, and JavaScript require boilerplate `#include`/`using namespace`/`import`/`package` headers in nearly every file, so `auto` strips them for C-style languages while keeping Python `import` lines visible unless explicitly ignored.

### 55. How do you build a clean archive for grading or submission?
Run `python3 tools/make_submission_zip.py` (stdlib `zipfile` only), which creates `codesleuth_submission.zip` excluding `runs/*`, `__pycache__`, `.pytest_cache`, `.venv`, `.git`, `audit*`, and existing `.zip` files, and prints included/excluded counts.
