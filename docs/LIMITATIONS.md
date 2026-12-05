# CodeSleuth — Limitations & Ethical Guidelines

CodeSleuth is designed to assist instructors with large cohorts while avoiding automated false accusations. Knowing what the detector **cannot** do is just as important as knowing what it can do.

---

## Technical Limitations

1. **Control-Flow Rewrites (e.g., `for` loop rewritten as `while` loop):**
   - Because Python keywords (`for`, `while`) and loop mechanics (`range(...)` vs manual index initialization `i = 0` and `i += 1`) are preserved during normalization, converting every `for` loop into a `while` loop breaks 7-token k-grams inside loops.
   - As demonstrated by `s12_danish.py` vs `s04_ayesha.py` in `sample_data/`, CodeSleuth partially detects the match (`Low` ~51.5% rather than `High`), so it may fall below a strict 55% threshold.

2. **Completely Different Algorithms for the Same Output:**

   - If a student copies an idea and writes a genuinely different implementation (e.g., iterative dynamic programming vs. recursion, or replacing manual loops with built-in comprehensions/libraries), token sequences differ and CodeSleuth will not flag it.

3. **Very Short Assignments & Tiny Files:**
   - Simple exercises naturally produce nearly identical submissions from honest students.
   - Files with fewer than `MIN_TOKENS = 30` cleaned code tokens (or `TEXT_MIN_TOKENS = 60` content words for `.txt`/`.docx` prose) are labeled **`Not enough data`** and are never flagged.

4. **Inline Code Reordering Within a Single Function:**
   - Reordering entire functions is caught well by Rabin-Karp fingerprints (even though LCS drops). However, shuffling every individual line inside a small loop disrupts both $k$-grams ($k = 7$) and LCS order.

5. **Scope of Supported File Types (and Deliberate Exclusions):**
   - CodeSleuth supports `.py`, `.ipynb` (code cells only), `.cpp`/`.cc`/`.cxx`/`.hpp`, `.c`/`.h`, `.java`, `.js`, `.txt`, and `.docx` (text & tables from `word/document.xml`).
   - It intentionally does **not** support `.pdf`, legacy binary `.doc`, images/OCR, slide decks, paraphrase/synonym detection, or internet/LLM source checking. Unsupported uploads (like `.pdf`) are safely skipped with a clear warning.

6. **Notebook (`.ipynb`) Edge Cases:**
   - **Markdown-only notebooks (`0` code cells):** Extracted cleanly as empty text and labeled `Not enough data` rather than skipped at load time. In tiny batches (e.g., 3 identical notebooks + 1 independent notebook + 1 empty markdown notebook), the empty file still counts toward `N = 5` during common-code filtering (`ceil(0.60 * 5) = 3`), which can drop all hashes as "common" while `4` eligible files remain below the 5-file mass-alert threshold.
   - **Non-Python cell magics:** Drops `%` / `!` lines, so SQL/R/bash cell-magic contents would fall through to the Python tokenizer fallback if included.

7. **Prose (`.txt` / `.docx`) Paraphrasing, Synonym Replacement & Excluded Document Regions:**
   - While winnowing, chunk containment, and text evidence blocks (`extract_text_matching_blocks`: sentence blocks allowing 1-sentence filler gaps, or word-range blocks when punctuation is removed into 1 sentence) make text mode immune to punctuation tampering (`100.0%`), uppercasing (`100.0%`), sentence shuffling (`70.7%`), and moderate edits (`10%` synonyms = `79.6% High`), exact lowercased content-word matching cannot catch heavy paraphrasing without external NLP/LLM embeddings: in our benchmark, **~40% synonym substitution dropped similarity to `19.3%` (`None`)** and a **fully reworded essay scored `0.0%`** (still unflagged, as expected). Naive plural stemming remains omitted so English words ending in `s` (`class`, `analysis`, `bus`) are not mangled.
   - `.docx` parsing reads body paragraphs and tables from `word/document.xml` only; text boxes (`w:txbxContent`), headers, footers, footnotes, comments, and embedded images are ignored.

8. **C-Style Single-Pass Lexer & `ignore_imports` Default (`auto`):**
   - `ignore_imports` defaults to **`auto`**: automatically **ON** for C++, C, Java, and JavaScript (stripping `#include`, `#define`, `#pragma`, `using namespace`, `package`, `import` boilerplate) and **OFF** for Python and `.ipynb` unless explicitly enabled via `--ignore-imports` or the web UI checkbox.
   - JavaScript `/pattern/flags` regex literals are detected using a previous-token context heuristic (`=`, `(`, `return`, etc.) plus a same-line closing `/` requirement; exotic postfix expressions could parse `/` as division instead.
   - Custom C/C++ macros are tokenized as normal code rather than expanded.

9. **One Template per Scan & Cross-Language Isolation:**
   - Submissions are strictly isolated by language group (`.py`/`.ipynb` together; `.txt`/`.docx` together; `.cpp`, `.c`, `.java`, `.js` separate). Only one starter template can be attached per scan and applies solely to its matching language group.

10. **No External / Internet Plagiarism Check:**
   - CodeSleuth compares uploaded submissions against each other (and an optional starter template) locally. It does not search GitHub, StackOverflow, or LLM outputs outside the submitted batch.

11. **Mass Copying vs. Expected Common Code (> 50% of Class):**
   - If more than 50 percent of the class submits the same code, the common-code filter treats it as the expected solution. The mass similarity alert exists to catch this case, but a human must investigate.
   - **The trade-off in plain words:** There is an unavoidable balance between **false accusations** and **missed mass copying**. On simple homework tasks, most honest students naturally write the same short solution, so filtering code seen in >50% of files protects honest students from being falsely flagged. However, that same filter can accidentally hide a class-wide copy (or an un-uploaded starter template). The Mass Similarity Alert solves this safely: instead of automatically labeling >50% of the class as cheaters, it surfaces a clear manual-review banner listing the nearly identical files.

---

## Ethical & Academic Integrity Principles

- **Evidence, Not Proof:** A similarity percentage is never proof of academic misconduct. Instructors must inspect the side-by-side highlighted blocks before drawing conclusions.
- **No Code Execution:** Uploaded student files are treated purely as untrusted text and are never imported, `eval`'d, or executed.
- **Local & Private:** All analysis runs locally (no third-party APIs or CDNs), keeping student submissions confidential.
