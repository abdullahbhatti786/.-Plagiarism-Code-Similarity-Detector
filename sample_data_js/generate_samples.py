"""Generate synthetic JavaScript similarity test dataset (stdlib only)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

FILES: dict[str, str] = {
    "js01_copied_a.js": """import fs from 'fs';

function quickSort(arr) {
  if (arr.length <= 1) {
    return arr;
  }
  const pivot = arr[Math.floor(arr.length / 2)];
  const smaller = [];
  const equal = [];
  const larger = [];
  for (let i = 0; i < arr.length; i += 1) {
    if (arr[i] < pivot) {
      smaller.push(arr[i]);
    } else if (arr[i] > pivot) {
      larger.push(arr[i]);
    } else {
      equal.push(arr[i]);
    }
  }
  return [...quickSort(smaller), ...equal, ...quickSort(larger)];
}

export function normalizeScores(rawLine) {
  const tokens = rawLine.trim().split(/\\s+/);
  const nums = tokens.map((t) => parseInt(t, 10)).filter((v) => !isNaN(v));
  const sorted = quickSort(nums);
  return `Sorted (${sorted.length}): ${sorted.join(', ')}`;
}
""",
    "js02_copied_b.js": """import path from 'path';

function qSort(items) {
  if (items.length <= 1) {
    return items;
  }
  const midVal = items[Math.floor(items.length / 2)];
  const lowList = [];
  const sameList = [];
  const highList = [];
  for (let idx = 0; idx < items.length; idx += 1) {
    if (items[idx] < midVal) {
      lowList.push(items[idx]);
    } else if (items[idx] > midVal) {
      highList.push(items[idx]);
    } else {
      sameList.push(items[idx]);
    }
  }
  return [...qSort(lowList), ...sameList, ...qSort(highList)];
}

export function cleanGrades(lineText) {
  const parts = lineText.trim().split(/[,;]+/);
  const values = parts.map((p) => parseInt(p, 10)).filter((x) => !isNaN(x));
  const ordered = qSort(values);
  return `Output [${ordered.length}]: ${ordered.join(' | ')}`;
}
""",
    "js03_independent.js": """class BoundedCache {
  constructor(limit = 32) {
    this.limit = limit;
    this.store = new Map();
  }

  get(key) {
    if (!this.store.has(key)) {
      return null;
    }
    const val = this.store.get(key);
    this.store.delete(key);
    this.store.set(key, val);
    return val;
  }

  put(key, val) {
    if (this.store.has(key)) {
      this.store.delete(key);
    } else if (this.store.size >= this.limit) {
      const oldest = this.store.keys().next().value;
      this.store.delete(oldest);
    }
    this.store.set(key, val);
  }
}

console.log(new BoundedCache(4).get('missing'));
""",
    "js04_other.js": """function runTaskQueue(tasks, maxWorkers) {
  const active = [];
  const finished = [];
  let cursor = 0;

  while (cursor < tasks.length || active.length > 0) {
    while (active.length < maxWorkers && cursor < tasks.length) {
      const job = tasks[cursor++];
      active.push({ id: job.id, remaining: job.duration });
    }
    active.sort((a, b) => a.remaining - b.remaining);
    const done = active.shift();
    if (done) {
      finished.push(done.id);
    }
  }
  return finished;
}

console.log(JSON.stringify(runTaskQueue([{ id: 'A', duration: 3 }], 2)));
""",
    "template.js": """export function parseLines(rawInput) {
  return rawInput
    .split('\\n')
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
}

export function reportResult(label, score) {
  console.log(`${label}: ${score}`);
}
""",
    "js05_reordered.js": """import fs from 'fs';

export function normalizeScores(rawLine) {
  const tokens = rawLine.trim().split(/\\s+/);
  const nums = tokens.map((t) => parseInt(t, 10)).filter((v) => !isNaN(v));
  const check = nums.length;
  const sorted = quickSort(nums);
  return `Sorted (${sorted.length} of ${check}): ${sorted.join(', ')}`;
}

function quickSort(arr) {
  if (arr.length <= 1) {
    return arr;
  }
  const pivot = arr[Math.floor(arr.length / 2)];
  const smaller = [];
  const equal = [];
  const larger = [];
  for (let i = 0; i < arr.length; i += 1) {
    if (arr[i] < pivot) {
      smaller.push(arr[i]);
    } else if (arr[i] > pivot) {
      larger.push(arr[i]);
    } else {
      equal.push(arr[i]);
    }
  }
  return [...quickSort(smaller), ...equal, ...quickSort(larger)];
}
""",
    "js06_trie.js": """class PrefixTrie {
  constructor() {
    this.root = Object.create(null);
  }

  insertWord(word) {
    let cur = this.root;
    for (const ch of word) {
      if (!cur[ch]) cur[ch] = Object.create(null);
      cur = cur[ch];
    }
    cur.$end = true;
  }

  hasPrefix(prefix) {
    let cur = this.root;
    for (const ch of prefix) {
      if (!cur[ch]) return false;
      cur = cur[ch];
    }
    return true;
  }
}

const trie = new PrefixTrie();
trie.insertWord('code');
console.log(trie.hasPrefix('co'));
""",
    "js07_template_only.js": """export function parseLines(text) {
  return text
    .split('\\n')
    .map((row) => row.trim())
    .filter((row) => row.length > 0);
}

export function reportResult(title, val) {
  console.log(`${title}: ${val}`);
}
""",
    "js08_short.js": """function id(x) {
  return x + 1;
}
console.log(id(5));
""",
}


def generate() -> None:
    for fname, content in FILES.items():
        (BASE_DIR / fname).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"Generated {len(FILES)} files in {BASE_DIR}")
