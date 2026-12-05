# Expected Results: sample_data_notebooks

## Dataset Composition (7 .ipynb + 1 .py)
- `nb01_ali.ipynb` — Jupyter notebook (string & list cell `source` formats, `%matplotlib inline`, `!pip install`, markdown cell, cell outputs) implementing histogram + top-k frequency analyzer
- `nb02_sara.ipynb` — Copied notebook with outputs cleared, `%time` magic inserted, markdown changed, variables renamed
- `nb03_hamza.py` — Standalone `.py` file containing the same top-k frequency logic as `nb01_ali.ipynb`
- `nb04_ayesha.ipynb` — Independent notebook implementing graph topological sort
- `nb05_markdown_only.ipynb` — Valid notebook containing only markdown cells (0 code cells -> marked `"Not enough data"`)
- `nb06_corrupt.ipynb` — Invalid JSON file (must be skipped cleanly with a warning)
- `nb07_usman.ipynb` — Independent notebook implementing a Prefix Trie
- `nb08_bilal.ipynb` — Independent notebook implementing a Fenwick Tree

## Expected Behavior (threshold = 55%, k = 7)
1. **Language group:** Single `"python"` group containing the 7 loadable submissions (`nb01_ali`, `nb02_sara`, `nb03_hamza`, `nb04_ayesha`, `nb05_markdown_only`, `nb07_usman`, `nb08_bilal`), proving `.ipynb` and `.py` are compared together.
2. **Expected Plagiarism Group (1):** `nb01_ali`, `nb02_sara`, `nb03_hamza` (all High similarity >= 75%).
3. **Independent / Short:** `nb04_ayesha`, `nb07_usman`, `nb08_bilal` stay ungrouped; `nb05_markdown_only` gets `"Not enough data"`.
4. **Skipped Files / Warnings (1):** `nb06_corrupt.ipynb` (invalid JSON) is skipped with a clear warning without failing the scan.
