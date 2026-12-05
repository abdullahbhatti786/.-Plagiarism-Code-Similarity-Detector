# Expected Results: sample_data_text

## Dataset Composition (18 prose submissions across .txt/.docx + 1 template)
- `template.txt` — Assignment prompt question text (auto-detected when scanning `sample_data_text`)
- `t01_ali.txt` — Original Essay A (Hash Tables & Graph Representations) + `References`
- `t02_sara.docx` — Identical Essay A in `.docx` (Heading1, bold runs, Georgia/Calibri fonts, numeric table) + different References
- `t03_hamza.docx` — `.docx` copy of `t01_ali.txt` with filler paragraph + summary table
- `t04_noor.txt` — Original Essay B (Dynamic Programming & LCS)
- `t05_usman.docx` — `.docx` copy of `t04_noor.txt` with Heading1, bold runs, numeric table
- `t06_ayesha.txt` — Independent essay on B-tree disk page indexing
- `t07_bilal.docx` — Independent essay on Bloom filters and bit arrays
- `t08_omar.txt` — Very short note (`< 60` content words)
- `t09_commas.txt` — Punctuation-only disguise of `t01_ali` (periods replaced with commas, single paragraph)
- `t10_uppercase.txt` — Uppercase-only, zero-punctuation copy of `t01_ali`
- `t11_synonym10.txt` — ~10% synonym swap of `t01_ali`
- `t12_reordered_filler.txt` — Reordered paragraphs + filler sentences added to `t01_ali`
- `t13_chain1.txt` — Shortest-path essay first half + shared bridge half
- `t14_chain2.txt` — Shared bridge half (w/ `t13_chain1`) + shared Bellman-Ford half (w/ `t15_chain3`)
- `t15_chain3.docx` — Shared Bellman-Ford half (w/ `t14_chain2`) + distinct Flow essay half (`.docx`)
- `t16_question_only.txt` — Submitted only the assignment prompt (`template.txt`)
- `t17_shared_def.txt` — Shares ONLY 1 standard definition paragraph with `t01_ali`; remainder is an independent Red-Black Tree essay
- `t18_reworded.txt` — Fully reworded paraphrase of `t01_ali` (expected NOT flagged)

## Expected Behavior (threshold = 55%, k_text = 5)
1. **Language group:** `"text"` (unit `"sentences"`), mixing `.txt` and `.docx`; `template.txt` auto-detected and excluded.
2. **Group A (Hash Tables):** `{t01_ali, t02_sara, t03_hamza, t09_commas, t10_uppercase, t11_synonym10, t12_reordered_filler}` (`t01_ali` vs `t02_sara`, `t09_commas`, `t10_uppercase` all `~100%` High).
3. **Group B (Dynamic Programming):** `{t04_noor, t05_usman}` (`100%` High, formatting/table in `.docx` does not degrade score).
4. **Group C (3-File Transitive Chain):** `{t13_chain1, t14_chain2, t15_chain3}` connected transitively via `t14_chain2`.
5. **Ungrouped / Unflagged / Short:**
   - Independent: `t06_ayesha`, `t07_bilal`
   - Definition-only overlap: `t17_shared_def` (`< 55%`)
   - Assignment question only: `t16_question_only` (template hashes stripped -> unflagged)
   - Fully reworded paraphrase: `t18_reworded` (`< 55%`, NOT flagged)
   - Very short: `t08_omar` (`"Not enough data"`)
