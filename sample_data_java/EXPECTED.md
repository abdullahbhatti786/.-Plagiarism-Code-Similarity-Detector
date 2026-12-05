# Expected Results: sample_data_java

## Dataset Composition (8 Java submissions + 1 template)
- `template.java` — Starter I/O & result formatting skeleton
- `j01_copied_a.java` — Binary Search Tree insert/inorder/search implementation
- `j02_copied_b.java` — Copied from `j01_copied_a.java` (different package/import lines, renamed class/methods/variables)
- `j03_independent.java` — Independent Breadth-First Search on adjacency list
- `j04_other.java` — Independent matrix multiplier & transpose
- `j05_reordered.java` — Copied from `j01_copied_a.java` with methods reordered and filler statements added
- `j06_dijkstra.java` — Independent priority-queue Dijkstra shortest path
- `j07_template_only.java` — Contains only the starter `template.java` boilerplate
- `j08_short.java` — Very short stub (`< 30` tokens)

## Expected Behavior (threshold = 55%, k = 7, --template sample_data_java/template.java)
1. **Language group:** `"java"` (8 student files).
2. **Expected Plagiarism Group (1):** `j01_copied_a`, `j02_copied_b`, `j05_reordered` connected cleanly (High/Medium).
3. **Independent / Template / Short:** `j03_independent`, `j04_other`, `j06_dijkstra`, and `j07_template_only` remain ungrouped and unflagged; `j08_short` gets `"Not enough data"`.
