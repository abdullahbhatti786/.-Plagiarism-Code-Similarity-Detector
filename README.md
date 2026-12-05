# CodeSleuth: Multi-Language Code & Text Similarity Detector

CodeSleuth is an academic similarity detector built for a Data Structures & Algorithms (DSA) course. Instructors upload student submissions (`.py`, `.ipynb`, `.cpp`/`.cc`/`.cxx`/`.hpp`, `.c`/`.h`, `.java`, `.js`, `.txt`, `.docx`, or a `.zip` archive, plus an optional starter template), and CodeSleuth isolates comparisons per language group, surfaces ranked similarity scores, side-by-side highlighted matching blocks, clustered heatmaps, and copying rings discovered via DFS/BFS.

> **Core Principle:** *Similarity is evidence, not proof.* CodeSleuth never accuses a student—it highlights structural or textual overlap for human instructor review. Student files are read strictly as text/XML/JSON and are never executed, compiled, or imported.

**Workspace Layout:**
- `1_project/` — Everything needed to run, test, demo, and submit CodeSleuth.
- `2_extras/` — Audit reports, UI design exports, external test packs, archives, exported CSVs/screenshots, and proposal (see `../2_extras/INDEX.md`).

---

## Supported File Types & Language Groups

| Group | Extensions | Unit | How It Is Normalized |
|---|---|---|---|
| **Python** | `.py`, `.ipynb` | Lines | Stdlib `tokenize` AST-free lexer (or code-cell extractor dropping `%`/`!` magics for `.ipynb`) |
| **C++** | `.cpp`, `.cc`, `.cxx`, `.hpp` | Lines | Hand-written single-pass character lexer (comments, `R"(...)"` raw strings, numbers, `#include`) |
| **C** | `.c`, `.h` | Lines | Hand-written single-pass character lexer |
| **Java** | `.java` | Lines | Hand-written single-pass character lexer (`package`/`import` boilerplate stripping) |
| **JavaScript** | `.js` | Lines | Hand-written single-pass character lexer (`` `...` `` templates, `/regex/` heuristic, `import`) |
| **Prose Text** | `.txt`, `.docx` | Sentences | Stdlib UTF-8/XML paragraph+table extractor, sentence splitter, stopword & References stripping, winnowed word LCS + chunk containment |

Cross-format comparisons within the same group work seamlessly (`.py` vs `.ipynb`, `.txt` vs `.docx`). Files from different language groups are never compared against each other. Unsupported types (e.g. `.pdf`) are safely skipped with a clear warning without failing the scan.

---

## Core DSA Algorithms (Written by Hand)

- **Code Normalization** (`engine/normalizer.py`) — Tokenizes Python source without executing it, removes comments/docstrings/whitespace, keeps keywords and operators, and maps identifiers to `ID`, numbers to `NUM`, and strings to `STR`.
- **Rabin-Karp Rolling Hash** (`engine/rabin_karp.py`) — Computes $k$-token fingerprints in $O(n)$ per file using polynomial rolling hashing with exact collision verification.
- **Inverted Index & Rarity Weighting** (`engine/fingerprint_index.py`) — Maps `hash -> {file_id: [positions]}`, strips starter template code and common class-wide code (`df / N > 0.5`), and weights rare shared code via $1 + \ln(N / df)$.
- **Longest Common Subsequence (DP)** (`engine/lcs.py`) — Memory-optimized two-row dynamic programming ($O(n \times m)$ time, $O(\min(n, m))$ space) over cleaned lines to resist inserted filler lines.
- **Graph Clustering (DFS & BFS)** (`engine/graph_cluster.py`) — Adjacency-list graph where edges connect pairs scoring $\ge$ threshold, with iterative stack-based DFS and `deque`-based BFS finding connected components.

---

## Setup

Requires **Python 3.10+**.

```bash
cd 1_project
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Running the Web App (Works 100% Offline)

```bash
python3 app.py
```

Open your browser to **http://127.0.0.1:5000**, drag and drop student files (`.py`, `.ipynb`, `.cpp`, `.c`, `.java`, `.js`, `.txt`, `.docx`, or a `.zip`), optionally attach a starter template (e.g. `sample_data/template.py`), and click **Run similarity check**.

---

## Running the Command-Line Tool (CLI)

First (optional) regenerate the sample dataset:

```bash
python3 sample_data/generate_samples.py
```

Run CodeSleuth on a folder or ZIP archive:

```bash
python3 cli.py sample_data --template sample_data/template.py
```

Available flags:
- `--template <file>`: Starter template file to exclude from matching in its language group. If omitted and the folder/ZIP contains `template.*` or `starter.*`, CodeSleuth auto-detects it and displays a notice.
- `--language <group>`: Optional filter (`python`, `cpp`, `c`, `java`, `javascript`, `text`)
- `--threshold <0..100>`: Minimum similarity percentage to flag and cluster (default `55`)
- `--k <3..15>`: Code Rabin-Karp token window size (default `7`)
- `--k-text <3..12>`: Prose content-word window size for `.txt`/`.docx` (default `5`)
- `--ignore-imports`: Drop `import`/`#include`/`package` lines across code languages (default `auto`: ON for C++/C/Java/JS, OFF for Python/`.ipynb`)
- `--no-ignore-references`: Keep `References`/`Bibliography`/`Works Cited` sections in `.txt`/`.docx`
- `--no-ignore-stopwords`: Keep common English stopwords in `.txt`/`.docx`

---

## Running the Automated Test Suite

```bash
python3 -m pytest -v
```

---

## Building a Clean Submission Archive

```bash
python3 tools/make_submission_zip.py
```

Builds `codesleuth_submission.zip` using Python's standard library only, excluding `runs/*`, caches, `.venv`, `audit*`, and `testpack/` (pass `--with-testpack` to include `testpack/` if present).

---

## Project Structure

```text
1_project/
├── app.py                  # Flask web server & JSON/CSV routes
├── cli.py                  # Command-line runner
├── config.py               # All constants, thresholds, upload limits
├── requirements.txt        # Flask and pytest
├── engine/
│   ├── file_loader.py      # Safe folder/ZIP/upload loader (zip-slip & size checks)
│   ├── languages.py        # Extension -> language group registry & adapters
│   ├── normalizer.py       # Python tokenize normalizer + regex fallback
│   ├── prose_normalizer.py # Sentence splitter, stopword & reference removal
│   ├── extractors/         # Hand-written .ipynb JSON & .docx ZIP/XML readers
│   ├── lexers/             # Hand-coded single-pass C/C++/Java/JS lexer
│   ├── rabin_karp.py       # Hand-written Rabin-Karp search & rolling k-grams
│   ├── fingerprint_index.py# Inverted index, template/common filtering, IDF weights
│   ├── lcs.py              # Two-row DP LCS & backtracking alignment
│   ├── scoring.py          # Combined scoring, prefiltering, block extraction
│   ├── graph_cluster.py    # Graph adjacency list, iterative DFS, deque BFS
│   └── report.py           # Per-language grouping, heatmap ordering, CSV/JSON
├── templates/              # Offline Jinja2 HTML views
├── static/                 # Offline CSS & vanilla JS (no CDNs)
├── sample_data*/           # Sample datasets (Python, mass copy, C++, Java, JS, notebooks, text)
├── tests/                  # Unit, lexer, extractor, integration, and Flask web tests
├── docs/                   # ALGORITHMS.md, DESIGN.md, LIMITATIONS.md, VIVA_QA.md
└── runs/                   # Saved scan JSON files (git-ignored)
```
