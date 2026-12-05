# CodeSleuth — Algorithms & Data Structures Explained

This guide explains every algorithm inside CodeSleuth in plain, beginner-friendly terms alongside worked examples and Big-O complexity.

---

## 1. Normalization (`engine/normalizer.py`)

### What it does
Before comparing two programs, CodeSleuth creates a cleaned token sequence of each file without changing the original source file:
1. Comments (`# ...`) and standalone docstrings (`"""..."""`) are removed.
2. Blank lines and formatting spaces are ignored, while Python `INDENT` and `DEDENT` tokens are kept so block structure stays intact.
3. Python keywords (`def`, `for`, `if`, `while`, `return`, etc.) and common built-ins (`len`, `range`, `print`, etc.) stay as they are.
4. All user-chosen variable and function names become `ID`, numbers become `NUM`, and non-docstring strings become `STR`.
5. Each cleaned token stores its original 1-based line number.
6. Every distinct token string is mapped to a unique integer `>= 1` in one shared vocabulary.

### Example
```python
# Student A
biggest = numbers[0]

# Student B
best = values[0]
```
Both become: `ID = ID [ NUM ]`

### Complexity
- **Time:** $O(N)$ per file, where $N$ is the number of characters in the file.
- **Space:** $O(T)$ where $T$ is the number of cleaned tokens.

---

## 2. Rabin-Karp Rolling Hash (`engine/rabin_karp.py`)

### Why we use a rolling hash
We slide a window of $k$ tokens (default $k = 7$) across a file. Hashing each window from scratch would take $O(n \cdot k)$ time. A polynomial rolling hash updates the hash in $O(1)$ per step, reducing the whole file to $O(n)$.

### Formula
Treat a window of $k$ token integers $[t_0, t_1, \dots, t_{k-1}]$ as a base-$B$ number modulo a large prime $M$:

$$H = (t_0 B^{k-1} + t_1 B^{k-2} + \dots + t_{k-1}) \bmod M$$

When the window slides right by 1 token (dropping `first` and adding `new`):

$$H_{\text{new}} = \left((H_{\text{old}} - \text{first} \cdot B^{k-1}) \cdot B + \text{new}\right) \bmod M$$

### Worked Numeric Example
Let $k = 3$, $B = 10$, $M = 97$, and token integers $= [2, 5, 3, 7]$.
1. Precompute $B^{k-1} \bmod M = 10^2 \bmod 97 = 3$.
2. **First window `[2, 5, 3]`:**
   $$H_0 = (2 \cdot 100 + 5 \cdot 10 + 3) \bmod 97 = 253 \bmod 97 = 59$$
3. **Slide to second window `[5, 3, 7]`** (`first = 2`, `new = 7`):
   $$H_1 = ((59 - 2 \cdot 3) \cdot 10 + 7) \bmod 97 = (53 \cdot 10 + 7) \bmod 97 = 537 \bmod 97 = 52$$
4. **Verify directly:**
   $$(5 \cdot 100 + 3 \cdot 10 + 7) \bmod 97 = 537 \bmod 97 = 52 \quad \checkmark$$

### Collision Verification
Two different $k$-grams can theoretically produce the same hash modulo $M$. Whenever two hashes match (in `rabin_karp_search` or `FingerprintIndex.get_shared_matches`), CodeSleuth compares the actual $k$-token slices directly before counting a match.

### Complexity
- **Time:** $O(n)$ per file for $n$ tokens.

---

## 3. Inverted Index & Common-Code Filtering (`engine/fingerprint_index.py`)

### Data Structure
A Python `dict` (hash table) maps:
```text
fingerprint_hash -> { file_id: [start_pos_1, start_pos_2, ...] }
```
To stop tight repeated loops from inflating match counts, each `(hash, file)` list is capped at 5 positions.

### Filtering & Rarity Weighting
1. **Template removal:** Any $k$-gram matching the instructor's starter file (verified by exact slice equality) is deleted.
2. **Common-code removal:** For each hash, document frequency $df$ counts how many files contain it. When $N \ge 5$ files are scanned, any hash with $df / N > 0.5$ is dropped as natural/expected class code.
3. **Rarity weight (IDF-style):** Each surviving hash receives weight:
   $$w(h) = 1 + \ln\left(\frac{N}{df(h)}\right)$$
   Code shared by only 2 students gets a higher weight than code shared by 40% of the class.

### Complexity
- **Build time:** $O(T)$ average across $T$ total tokens.
- **Lookup:** $O(1)$ average per hash.

---

## 4. Longest Common Subsequence — Dynamic Programming (`engine/lcs.py`)

### Why LCS complements Rabin-Karp
Rabin-Karp breaks if a student inserts dummy filler lines every few lines, because the $k$-token windows no longer match contiguously. LCS operates on sequences of cleaned-line hashes and finds the longest subsequence appearing in the same relative order, skipping over inserted lines.

### Recurrence
For sequences $A[0..n-1]$ and $B[0..m-1]$:
- If $A[i-1] = B[j-1]$: $\text{dp}[i][j] = \text{dp}[i-1][j-1] + 1$
- Else: $\text{dp}[i][j] = \max(\text{dp}[i-1][j], \text{dp}[i][j-1])$

### Worked Table Example (`A = "ABCBDAB"`, `B = "BDCABA"`)
|   |   | B | D | C | A | B | A |
|---|---|---|---|---|---|---|---|
|   | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **A** | 0 | 0 | 0 | 0 | 1 | 1 | 1 |
| **B** | 0 | 1 | 1 | 1 | 1 | 2 | 2 |
| **C** | 0 | 1 | 1 | 2 | 2 | 2 | 2 |
| **B** | 0 | 1 | 1 | 2 | 2 | 3 | 3 |
| **D** | 0 | 1 | 2 | 2 | 2 | 3 | 3 |
| **A** | 0 | 1 | 2 | 2 | 3 | 3 | 4 |
| **B** | 0 | 1 | 2 | 2 | 3 | 4 | 4 |

Result = **4** (e.g., `BCBA` or `BDAB`).

### Memory Optimization & Prefiltering
Because row $i$ only reads row $i - 1$, `lcs_length` keeps only **two rows** of size $\min(n, m) + 1$, cutting space from $O(n \cdot m)$ to $O(\min(n, m))$. Furthermore, pairs whose fingerprint ratio is below `PREFILTER = 0.10` skip LCS completely.

---

## 5. Combined Score & Matching Blocks (`engine/scoring.py`)

$$\text{fingerprint\_score} = \frac{\sum_{h \in A \cap B} w(h)}{\min(\text{total\_weight}(A), \text{total\_weight}(B))}$$

$$\text{lcs\_score} = \frac{\text{LCS}(A, B)}{\min(\text{lines}(A), \text{lines}(B))}$$

$$\text{final\_score} = 100 \times (0.6 \cdot \text{fingerprint\_score} + 0.4 \cdot \text{lcs\_score})$$

To extract highlighted side-by-side blocks, shared $(pos_A, pos_B)$ matches are grouped by diagonal ($pos_A - pos_B = \text{constant}$), merged into consecutive token spans, mapped back to 1-based original line ranges, merged when both intervals overlap/touch, and filtered to blocks of at least 2 lines.

---

## 6. Graph Clustering with DFS & BFS (`engine/graph_cluster.py`)

- **Graph representation:** Adjacency list `dict[str, list[tuple[str, float]]]` where each student is a node and pairs with `final_score >= threshold` form undirected edges.
- **Iterative DFS:** Uses an explicit Python `list` stack (no recursion, avoiding `RecursionError` on long chains).
- **BFS:** Uses `collections.deque` (FIFO queue) for level-by-level discovery.
- **Groups:** Connected components with $\ge 2$ members are reported as plagiarism groups with `size`, `avg_score`, and `max_score`.

### Complexity
- **Time:** $O(V + E)$ for both DFS and BFS, where $V$ is the number of submissions and $E$ is the number of edges above the threshold.
- **Space:** $O(V + E)$ for the adjacency list and visited set.

---

## 7. Multi-Language Lexing, Extraction & Prose Normalization

### 7.1 C-Style Single-Pass Lexer (`engine/lexers/c_like.py`)
Instead of fragile backtracking regular expressions, `.cpp`, `.c`, `.java`, and `.js` files are normalized by a single left-to-right character scanner running in $O(N)$ worst-case time:
- Maintains explicit line counters across `//` comments, `/* ... */` multi-line comments, C++ `R"delim(...)delim"` raw strings, and JavaScript `` `...${expr}...` `` template literals so side-by-side highlighting highlights exact original line numbers.
- Collapses numbers (including hex `0x1F`, binary `0b1010`, C++14 `1'000'000` and Java/JS `1_000_000` separators) to `NUM`, strings/chars/JS regex literals to `STR`, and non-keyword identifiers to `ID`, while keeping each language's reserved keywords and standard names (`cout`, `System`, `console`, `printf`, etc.).
- When `ignore_imports` is enabled, strips `#include`/`#define`/`#pragma`, `using namespace ...;`, Java `package`/`import`, and ES6 `import ...` headers. Unterminated quotes or comments never raise exceptions—the lexer safely flags `mode="fallback"` and returns all recovered tokens.

### 7.2 Jupyter Notebooks & Word Documents (`engine/extractors/`)
- **`.ipynb` (`ipynb_reader.py`):** Uses stdlib `json.loads` only (never runs kernel code). Concatenates code cells in order (supporting both string and list `source` fields), drops `%` magic and `!` shell lines, excludes markdown/outputs, and feeds the virtual Python script into `engine/normalizer.py` inside the unified `"python"` group so `.ipynb` and `.py` submissions compare directly.
- **`.docx` (`docx_reader.py`):** Uses stdlib `zipfile` + `xml.etree.ElementTree` on `word/document.xml` (no `python-docx`). Enforces strict zip-bomb and XML-bomb checks (`<= 500` entries, `<= 10 MB` XML, `<= 100:1` compression ratio, rejects `<!DOCTYPE` and `<!ENTITY`), extracts `<w:p>` paragraphs and `<w:tbl>` cells in document order, and feeds sentences into `prose_normalizer.py`.

### 7.3 Prose Normalization & Punctuation-Independent Scoring (`engine/prose_normalizer.py`, `engine/scoring.py`)
- `.txt` and `.docx` form a shared `"text"` group (so identical essays submitted in `.txt` and `.docx` match ~100%).
- Sentences are split carefully without breaking on abbreviations (`Dr.`, `e.g.`, `i.e.`, `Fig.`) or decimals (`3.14`).
- Optional References stripping drops `References` / `Bibliography` / `Works Cited` headings and everything after them (`ignore_references=True`).
- Words are Unicode NFKC-normalized and lowercased; numbers map to `NUM`; ~150 common English stopwords are stripped (`ignore_stopwords=True`).
- Uses `TEXT_K = 5` content-word shingles, `TEXT_MIN_TOKENS = 60` content words, and sentence-level viewer blocks (`unit_label="sentences"`).

**Why prose does not run LCS over sentence boundaries:** Replacing periods with commas merges an essay into 1 sentence, which previously collapsed sentence LCS from `100%` to `0%` (dropping the overall score from `100%` to `60%`). For `kind == "prose"`, `score_all_pairs` instead computes three punctuation-independent signals:
1. **Weighted Fingerprint Overlap (`40%`):** Standard Rabin-Karp $k=5$ word shingles after template & common-phrase removal.
2. **Winnowed Word-Chunk LCS (`20%`):** From surviving non-template/non-common $k$-gram hashes in the word stream, monotonic-deque **winnowing** (`PROSE_WINNOW_WINDOW = 4`, scaling up on documents over ~1,200 hashes so `len(anchors) <= 600` and 20,000-word essays finish in $< 5\text{s}$) picks content-anchored hashes invariant to `.`, `,`, capitalization, and localized insertions, then runs `lcs_length` on those anchors.
3. **Chunk Containment (`40%`):** Computes `max(|chunks_3(A) & chunks_3(B)| / min(|A|, |B|), |sents(A) & sents(B)| / min(|sents(A)|, |sents(B)|))` using template- and common-filtered 3-word normalized chunks (`PROSE_CONTAINMENT_CHUNK = 3`) and normalized sentences, catching shuffled sentences cleanly.

**Worked Example:** Suppose normalized word 5-gram hashes are `[41, 18, 72, 12, 55, 30, 81]` with winnowing window $W = 4$:
- Window `[41, 18, 72, 12]` -> min is `12` (index 3). Emit `12`.
- Window `[18, 72, 12, 55]` -> min is still `12` (index 3). Do not re-emit.
- Window `[72, 12, 55, 30]` -> min is still `12` (index 3). Do not re-emit.
- Window `[12, 55, 30, 81]` -> min is still `12` (index 3). Do not re-emit.
- Even if periods are replaced by commas or filler words are added *after* index 6, anchor `12` stays unchanged (`100.0%` for commas/uppercase disguises; `78.3%` with filler after every sentence; `70.7%` when all 10 sentences are shuffled).

### 7.4 Language Isolation (`engine/languages.py`, `engine/report.py`)
Submissions are partitioned by `language` group (`python`, `cpp`, `c`, `java`, `javascript`, `text`) before vocabulary building, Rabin-Karp indexing, scoring, clustering, and mass-similarity alerting, then merged into one report. Files from different language groups are never compared against each other.

### 7.5 Text-Mode Evidence Blocks (`engine/scoring.py`)
For `kind == "prose"`, `extract_text_matching_blocks` builds side-by-side evidence without altering any similarity score:
- **Multi-sentence prose:** Maps both $k=5$ matches and shared 3-word content chunks to 1-based sentence numbers and merges intervals with `max_gap=1` (bridging single-sentence filler insertions while preserving shuffled sentences).
- **Single-sentence / unpunctuated prose:** When either file has only 1 sentence (e.g., periods replaced by commas), emits 1-based word-range blocks (`unit="word"`) rendered with inline `<mark>` highlights and `Words X–Y` jump chips in `pair.html`.
