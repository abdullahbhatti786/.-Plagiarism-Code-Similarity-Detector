# Expected Results: sample_data_cpp

## Main Dataset Composition (13 C++ submissions + 1 template)
- `template.cpp` — starter input/output harness (`readNumbers`, `printAnswer`)
- `c01_ali.cpp` — Merge Sort + Binary Search implementation
- `c02_sara.cpp` — Copied from `c01_ali.cpp` (renamed variables/functions, rewritten comments)
- `c03_hamza.cc` — Copied from `c01_ali.cpp` using `.cc` extension (reformatted, comments added, `template.cpp` skeleton included)
- `c04_noor.cpp` — Dijkstra shortest path using priority queue & adjacency list
- `c05_usman.cpp` — Copied from `c04_noor.cpp` (renamed identifiers, swapped two helper definitions)
- `c06_ayesha.cpp` — Independent 0/1 Knapsack dynamic programming solution
- `c07_bilal.cpp` — Independent stack-based balanced brackets & RPN evaluator
- `c08_omar.cpp` — Very short stub (`< 30` tokens)
- `c09_fatima.cpp` — Contains only the starter `template.cpp` code
- `c10_chain1.cpp` — Disjoint-set Kruskal MST + helper utilities (shares first half with `c11_chain2`)
- `c11_chain2.cpp` — Bridges `c10_chain1` (top half) and `c12_chain3` (bottom half)
- `c12_chain3.cpp` — Shares bottom half (Floyd-Warshall matrix pass) with `c11_chain2`, distinct top half
- `c13_unterminated.cpp` — Contains an unterminated string literal `"oops` (must not crash; `mode == "fallback"`)

## Separate Mass-Copy Subfolder (`sample_data_cpp/mass_copy/`, 10 files)
- `mc01_copy1.cpp` .. `mc06_copy6.cpp` — 6 renamed copies (`60%` of subfolder)
- `mc07_indep1.cpp` .. `mc10_indep4.cpp` — 4 independent C++ programs

## Expected Behavior (threshold = 55%, k = 7)
1. **Main dataset (`--template sample_data_cpp/template.cpp`):**
   - **Group 1:** `c01_ali`, `c02_sara`, `c03_hamza` (High similarity, >= 75%)
   - **Group 2:** `c04_noor`, `c05_usman` (High similarity, >= 75%)
   - **Group 3 (3-student chain):** `c10_chain1`, `c11_chain2`, `c12_chain3` connected transitively via `c11_chain2`
   - **Ungrouped / Safe:** `c06_ayesha`, `c07_bilal`, `c09_fatima` (template-only) unflagged; `c08_omar` marked `"Not enough data"`; `c13_unterminated` parsed cleanly in `mode="fallback"` without crashing.
2. **Mass-copy subfolder (`python3 cli.py sample_data_cpp/mass_copy`):**
   - **No normal group** (`groups_count == 0`, suppressed by `COMMON_RATIO = 0.5`), **Mass similarity alert** listing `mc01_copy1` .. `mc06_copy6`.
