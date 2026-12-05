"""Generate synthetic Jupyter Notebook + Python comparison dataset (stdlib only)."""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _nb(cells: list[dict]) -> str:
    return json.dumps(
        {
            "cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
            "nbformat": 4,
            "nbformat_minor": 5,
        },
        indent=2,
    )


def _code(src, outputs=None) -> dict:
    return {
        "cell_type": "code",
        "execution_count": 1,
        "metadata": {},
        "outputs": outputs or [],
        "source": src,
    }


def _md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": [text]}


CELL_1_ALI = [
    "%matplotlib inline\n",
    "!pip install -q numpy\n",
    "def build_frequency_map(items):\n",
    "    counts = {}\n",
    "    for val in items:\n",
    "        counts[val] = counts.get(val, 0) + 1\n",
    "    return counts\n",
]

CELL_2_ALI = (
    "def top_k_frequent(items, k):\n"
    "    freq = build_frequency_map(items)\n"
    "    buckets = [[] for _ in range(len(items) + 1)]\n"
    "    for key, cnt in freq.items():\n"
    "        buckets[cnt].append(key)\n"
    "    result = []\n"
    "    for idx in range(len(buckets) - 1, 0, -1):\n"
    "        for elem in sorted(buckets[idx]):\n"
    "            result.append(elem)\n"
    "            if len(result) == k:\n"
    "                return result\n"
    "    return result\n"
)

CELL_1_SARA = (
    "%time\n"
    "def count_occurrences(values):\n"
    "    histogram = {}\n"
    "    for entry in values:\n"
    "        histogram[entry] = histogram.get(entry, 0) + 1\n"
    "    return histogram\n"
)

CELL_2_SARA = [
    "def most_common_items(values, limit):\n",
    "    table = count_occurrences(values)\n",
    "    groups = [[] for _ in range(len(values) + 1)]\n",
    "    for item, total in table.items():\n",
    "        groups[total].append(item)\n",
    "    ranked = []\n",
    "    for bucket_idx in range(len(groups) - 1, 0, -1):\n",
    "        for word in sorted(groups[bucket_idx]):\n",
    "            ranked.append(word)\n",
    "            if len(ranked) == limit:\n",
    "                return ranked\n",
    "    return ranked\n",
]

HAMZA_PY = (
    "def build_frequency_map(data):\n"
    "    counts = {}\n"
    "    for x in data:\n"
    "        counts[x] = counts.get(x, 0) + 1\n"
    "    return counts\n\n"
    "def top_k_frequent(data, k):\n"
    "    freq = build_frequency_map(data)\n"
    "    buckets = [[] for _ in range(len(data) + 1)]\n"
    "    for token, cnt in freq.items():\n"
    "        buckets[cnt].append(token)\n"
    "    ans = []\n"
    "    for i in range(len(buckets) - 1, 0, -1):\n"
    "        for item in sorted(buckets[i]):\n"
    "            ans.append(item)\n"
    "            if len(ans) == k:\n"
    "                return ans\n"
    "    return ans\n"
)

AYESHA_TOPO = (
    "from collections import deque\n\n"
    "def topological_order(num_nodes, edges):\n"
    "    adj = [[] for _ in range(num_nodes)]\n"
    "    indeg = [0] * num_nodes\n"
    "    for src, dst in edges:\n"
    "        adj[src].append(dst)\n"
    "        indeg[dst] += 1\n"
    "    queue = deque([n for n in range(num_nodes) if indeg[n] == 0])\n"
    "    order = []\n"
    "    while queue:\n"
    "        cur = queue.popleft()\n"
    "        order.append(cur)\n"
    "        for nxt in adj[cur]:\n"
    "            indeg[nxt] -= 1\n"
    "            if indeg[nxt] == 0:\n"
    "                queue.append(nxt)\n"
    "    return order if len(order) == num_nodes else []\n"
)

USMAN_TRIE = (
    "class PrefixTrie:\n"
    "    def __init__(self):\n"
    "        self.root = {}\n\n"
    "    def add_word(self, word):\n"
    "        node = self.root\n"
    "        for ch in word:\n"
    "            node = node.setdefault(ch, {})\n"
    "        node['#'] = True\n\n"
    "    def starts_with(self, prefix):\n"
    "        node = self.root\n"
    "        for ch in prefix:\n"
    "            if ch not in node:\n"
    "                return False\n"
    "            node = node[ch]\n"
    "        return True\n"
)

BILAL_FENWICK = (
    "class FenwickTree:\n"
    "    def __init__(self, size):\n"
    "        self.tree = [0] * (size + 1)\n\n"
    "    def update(self, idx, delta):\n"
    "        pos = idx + 1\n"
    "        while pos < len(self.tree):\n"
    "            self.tree[pos] += delta\n"
    "            pos += pos & (-pos)\n\n"
    "    def prefix_sum(self, idx):\n"
    "        total = 0\n"
    "        pos = idx + 1\n"
    "        while pos > 0:\n"
    "            total += self.tree[pos]\n"
    "            pos -= pos & (-pos)\n"
    "        return total\n"
)


def generate() -> None:
    files: dict[str, str] = {
        "nb01_ali.ipynb": _nb([
            _md("# Assignment 2: Frequency Histogram\nAli's notebook submission."),
            _code(CELL_1_ALI, outputs=[{"output_type": "stream", "name": "stdout", "text": ["Installed"]}]),
            _md("Now compute the top-k items using bucket sort."),
            _code(CELL_2_ALI, outputs=[{"output_type": "execute_result", "data": {"text/plain": ["[1, 2]"]}}]),
        ]),
        "nb02_sara.ipynb": _nb([
            _md("## Sara's Lab Solution\nCompletely original writeup."),
            _code(CELL_1_SARA),
            _code(CELL_2_SARA),
        ]),
        "nb03_hamza.py": HAMZA_PY,
        "nb04_ayesha.ipynb": _nb([
            _md("# DAG Topological Sort"),
            _code(AYESHA_TOPO),
        ]),
        "nb05_markdown_only.ipynb": _nb([
            _md("# Notes Only\nNo code cells were executed in this notebook."),
        ]),
        "nb06_corrupt.ipynb": "{broken json without closing brace",
        "nb07_usman.ipynb": _nb([
            _md("# Prefix Trie Exercise"),
            _code(USMAN_TRIE),
        ]),
        "nb08_bilal.ipynb": _nb([
            _md("# Fenwick Binary Indexed Tree"),
            _code(BILAL_FENWICK),
        ]),
    }
    for fname, content in files.items():
        (BASE_DIR / fname).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"Generated 8 files in {BASE_DIR}")
