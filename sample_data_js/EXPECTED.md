# Expected Results: sample_data_js

## Dataset Composition (8 JavaScript submissions + 1 template)
- `template.js` — Starter CSV/stdout helper skeleton
- `js01_copied_a.js` — Quicksort + input parser using regex literals and template strings
- `js02_copied_b.js` — Copied from `js01_copied_a.js` (different `import` headers, renamed identifiers, modified regex/template strings)
- `js03_independent.js` — Independent Bounded LRU Cache
- `js04_other.js` — Independent priority-scheduled task queue simulator
- `js05_reordered.js` — Copied from `js01_copied_a.js` with functions reordered and extra filler lines
- `js06_trie.js` — Independent Prefix Trie implementation
- `js07_template_only.js` — Contains only `template.js` boilerplate
- `js08_short.js` — Very short stub (`< 30` tokens)

## Expected Behavior (threshold = 55%, k = 7, --template sample_data_js/template.js)
1. **Language group:** `"javascript"` (8 student files).
2. **Expected Plagiarism Group (1):** `js01_copied_a`, `js02_copied_b`, `js05_reordered`.
3. **Independent / Template / Short:** `js03_independent`, `js04_other`, `js06_trie`, `js07_template_only` remain ungrouped and unflagged; `js08_short` gets `"Not enough data"`.
