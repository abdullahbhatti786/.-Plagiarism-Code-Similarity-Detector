"""Generate synthetic prose (.txt + stdlib-built .docx) dataset."""

import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

BASE_DIR = Path(__file__).resolve().parent


def _build_styled_docx(
    heading: str,
    paragraphs: list[str],
    table_rows: list[tuple[str, str]] | None = None,
    references: list[str] | None = None,
) -> bytes:
    """Create a real valid .docx ZIP archive with headings, bold runs, fonts, and tables."""
    parts: list[str] = []
    # Heading 1 paragraph
    parts.append(
        "<w:p><w:pPr><w:pStyle w:val=\"Heading1\"/></w:pPr>"
        "<w:r><w:rPr><w:rFonts w:ascii=\"Georgia\"/><w:b/></w:rPr>"
        f"<w:t>{escape(heading)}</w:t></w:r></w:p>"
    )
    # Body paragraphs (splitting first word bold to test multiple <w:r> runs)
    for para in paragraphs:
        if " " in para:
            first, rest = para.split(" ", 1)
            parts.append(
                "<w:p>"
                f"<w:r><w:rPr><w:b/></w:rPr><w:t xml:space=\"preserve\">{escape(first)} </w:t></w:r>"
                f"<w:r><w:rPr><w:rFonts w:ascii=\"Calibri\"/></w:rPr><w:t>{escape(rest)}</w:t></w:r>"
                "</w:p>"
            )
        else:
            parts.append(f"<w:p><w:r><w:t>{escape(para)}</w:t></w:r></w:p>")

    if table_rows:
        rows_xml = []
        for col_a, col_b in table_rows:
            rows_xml.append(
                "<w:tr>"
                f"<w:tc><w:p><w:r><w:t>{escape(col_a)}</w:t></w:r></w:p></w:tc>"
                f"<w:tc><w:p><w:r><w:t>{escape(col_b)}</w:t></w:r></w:p></w:tc>"
                "</w:tr>"
            )
        parts.append(f"<w:tbl>{''.join(rows_xml)}</w:tbl>")

    if references:
        parts.append("<w:p><w:r><w:t>References</w:t></w:r></w:p>")
        for ref in references:
            parts.append(f"<w:p><w:r><w:t>{escape(ref)}</w:t></w:r></w:p>")

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(parts)}</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            "</Relationships>",
        )
        zf.writestr("word/document.xml", doc_xml.encode("utf-8"))
    return buf.getvalue()


ESSAY_HASH_HEADING = "Hash Tables and Graph Representations."
ESSAY_HASH_PARAS = [
    "Hash tables support average constant time insertion, deletion, and lookup operations when load factors stay bounded below threshold limits.",
    "Choosing an effective hash function distributes keys uniformly across buckets and minimizes clustering chains during dense insertions.",
    "Separate chaining stores colliding entries inside linked lists or dynamic arrays anchored at each bucket slot.",
    "Open addressing resolves collisions without pointer allocation by probing sequential slots such as linear, quadratic, or double hashing.",
    "Resizing doubles the underlying table capacity and rehashes existing keys whenever occupancy crosses seventy percent.",
    "Adjacency lists store sparse graphs cleanly using compact vertex neighbor arrays whose total memory scales linearly with edges.",
    "Depth first search explores branches recursively or via an explicit stack to classify connected components and detect cycles.",
    "Breadth first search visits vertices by distance layer using a queue and recovers shortest paths in unweighted networks.",
    "Careful benchmark experiments verify empirical runtime growth matches theoretical Big O predictions across random and adversarial inputs.",
]

ESSAY_DP_PARAS = [
    "Dynamic programming solves optimization problems cleanly whenever optimal solutions combine smaller overlapping subproblems recursively.",
    "Memoization augments recursive decomposition with a lookup dictionary that caches solved subproblems before returning repeated answers.",
    "Bottom up tabulation fills structured tables iteratively in topological order and eliminates recursive call stack overhead.",
    "Longest common subsequence computes maximum shared ordered length across sequences despite insertions, deletions, or scattered gaps.",
    "Backtracking through the completed grid reconstructs exact aligned matching blocks without checking exponential candidate subsets.",
    "Rolling array compression drops stale rows when transitions depend solely on immediately preceding matrix layers.",
    "Edit distance generalizes alignment cost by weighting character substitutions, insertions, and deletions uniformly across strings.",
    "String matching with Rabin Karp hashes sliding windows iteratively using modular polynomial arithmetic over token vocabularies.",
    "Algorithm engineers compare memory footprints alongside asymptotic complexity before deploying batch similarity scanners in classrooms.",
]

ESSAY_BTREE_PARAS = [
    "Balanced B-trees minimize mechanical disk seeks by packing dozens of sorted separator keys inside every page node.",
    "Database storage engines align node capacities precisely with four kilobyte operating system virtual memory blocks.",
    "Splitting full internal nodes propagates median boundary keys upward while keeping all leaf pointers uniformly balanced.",
    "Range queries scan sequential leaf links rapidly without revisiting ancestor directory pages repeatedly.",
    "B+ tree variants store payload tuples solely inside leaf pages, expanding branching factor inside upper routing directories.",
    "Write ahead logging guarantees crash durability whenever dirty index pages flush asynchronously onto solid state drives.",
    "Lock crabbing protocols coordinate concurrent reader threads safely alongside page split mutations during heavy workloads.",
    "Prefix compression shrinks variable string keys stored within high fanout directory blocks across archival workloads.",
    "Relational query optimizers estimate disk block transfer costs accurately using tree height and histogram selectivity.",
]

ESSAY_BLOOM_PARAS = [
    "Bloom filters track probabilistic set membership using compact bit arrays paired with multiple independent hash functions.",
    "Inserting a candidate item sets corresponding bit offsets without storing the original key bytes explicitly.",
    "Queries guarantee zero false negatives because every matching offset remains set after earlier insertion.",
    "False positive rates depend predictably upon array capacity, hash count, and stored element population sizes.",
    "Distributed caching proxies consult in-memory bit vectors before forwarding misses across expensive backend storage shards.",
    "Standard Bloom filters forbid individual deletions directly because clearing shared positions damages unrelated entries.",
    "Counting variants replace single bits with small counters to support incremental removals at modest memory expense.",
    "Network packet inspectors filter malicious signatures swiftly using cache-friendly vectorized bitwise probes.",
    "Scalable architectures chain fresh filter slices automatically whenever existing arrays exceed target saturation levels.",
]


def _swap_synonyms_10pct(text: str) -> str:
    syns = {
        "Hash": "Dictionary", "tables": "structures", "support": "provide",
        "average": "typical", "effective": "good", "distributes": "spreads",
        "buckets": "slots", "colliding": "clashing", "inside": "within",
        "resolves": "handles", "doubles": "expands", "sparse": "thin",
        "explores": "visits", "distance": "hop", "benchmark": "timing",
        "empirical": "observed", "predictions": "estimates",
    }
    words = text.split()
    changed = 0
    for idx, w in enumerate(words):
        if changed >= 14:
            break
        punct = w[-1] if w[-1] in ".,!" else ""
        stem = w[:-1] if punct else w
        if stem in syns:
            words[idx] = syns[stem] + punct
            changed += 1
    return " ".join(words)


CHAIN_PART_A = [
    "Dijkstra computes single-source shortest paths over weighted directed graphs containing strictly nonnegative edge costs.",
    "Priority queues retrieve minimum tentative distances repeatedly while relaxing outgoing neighbor edges iteratively.",
    "Greedy vertex finalization guarantees shortest paths never improve afterward once popped from min-heaps cleanly.",
    "Fibonacci heaps theoretically accelerate decrease-key calls although binary heaps win in practical cache benchmarks.",
    "Road navigation engines combine bidirectional Dijkstra searches alongside contraction hierarchies across continental networks.",
]

CHAIN_PART_B = [
    "Bellman-Ford evaluates all graph edges sequentially across V minus one passes to accommodate negative edge weights safely.",
    "Any distance improvement occurring during an extra V-th sweep exposes reachable negative-weight cycles unambiguously.",
    "Dynamic programming recurrence tracks edge count bounds explicitly before propagating updated distance estimates outward.",
    "Distributed distance-vector routing protocols borrow Bellman-Ford relaxation principles across autonomous internet routers.",
    "Shortest path faster algorithm variants place relaxed vertices inside FIFO queues to skip inactive edges cleanly.",
]

CHAIN_PART_C = [
    "Ford-Fulkerson maximizes network flow iteratively by finding augmenting paths inside residual capacity graphs.",
    "Edmonds-Karp chooses shortest augmenting paths via BFS to guarantee polynomial runtime independent of edge capacities.",
    "Minimum cut capacities equal maximum flow values precisely across directed source-to-sink capacity networks.",
    "Bipartite matching reductions model job scheduling allocations cleanly using unit-capacity auxiliary vertices.",
    "Push-relabel preflow methods track node excess heights locally instead of searching full end-to-end paths.",
]

REDBLACK_ESSAY = [
    "Red-black trees enforce balanced logarithmic search height via node color invariants during insertions and deletions.",
    "Every path from root down toward external sentinel leaves contains identical black node counts.",
    "Recoloring and local tree rotations restore color invariants within constant amortized structural updates.",
    "Java TreeMap and C++ std::map standard containers rely upon red-black balancing internally across sorted keys.",
    "AVL variants maintain stricter height balance differences favoring read-heavy workloads over frequent mutations.",
    "Ordered iterators traverse in-order pointers seamlessly across successor and predecessor links.",
    "Range splits and joins support persistent functional collections via copy-on-write parent path updates.",
    "Benchmark comparisons reveal memory cache locality impacts real lookup latency alongside Big O height bounds.",
]

FULLY_REWORDED_ESSAY = (
    "Associative dictionaries guarantee rapid insertions, updates, and queries when load percentages stay controlled. "
    "Well-crafted mapping formulas spread identifiers evenly throughout containers to prevent clustered lookups. "
    "Linked containers keep clashing records inside chained vectors attached per index slot. "
    "Probing strategies avoid extra pointers by inspecting nearby cells using linear, quadratic, or secondary steps. "
    "Capacity expansion doubles allocated arrays and reinserts records once fullness passes seventy percent. "
    "Neighbor arrays depict thin networks economically via compact per-node lists growing alongside edge counts. "
    "Recursive or stack-driven walks follow deep corridors to isolate clusters and catch cyclic loops. "
    "Layer-by-layer traversal scans unweighted links using FIFO lines to obtain minimal hop routes. "
    "Measured latency experiments confirm real execution times track formal asymptotic bounds under varied data."
)

PROMPT_TEXT = (
    "Assignment Prompt: Compare hash tables, balanced search trees, and graph traversal strategies regarding "
    "asymptotic runtime, memory overhead, collision resolution, and empirical cache behavior."
)


def generate() -> None:
    (BASE_DIR / "template.txt").write_text(PROMPT_TEXT + "\n", encoding="utf-8")

    ali_body = ESSAY_HASH_HEADING + "\n\n" + "\n\n".join(ESSAY_HASH_PARAS)
    ali_txt = ali_body + "\n\nReferences\nCormen T. Introduction to Algorithms. MIT Press 2022.\n"
    (BASE_DIR / "t01_ali.txt").write_text(ali_txt, encoding="utf-8")

    # Styled .docx matching t01_ali 100% (Heading1, Georgia/Calibri fonts, bold runs, numeric table)
    sara_docx = _build_styled_docx(
        heading=ESSAY_HASH_HEADING,
        paragraphs=ESSAY_HASH_PARAS,
        table_rows=[("1", "100"), ("2", "95")],
        references=["Sedgewick R. Algorithms Fourth Edition. Addison-Wesley 2011."],
    )
    (BASE_DIR / "t02_sara.docx").write_bytes(sara_docx)

    hamza_paras = ESSAY_HASH_PARAS[:4] + [
        "Additional commentary summarizes experimental observations across university laboratory workstations during testing."
    ] + ESSAY_HASH_PARAS[4:]
    hamza_docx = _build_styled_docx(
        heading=ESSAY_HASH_HEADING,
        paragraphs=hamza_paras,
        table_rows=[("Metric", "Result"), ("Load", "0.70")],
        references=["Weiss M. Data Structures and Algorithm Analysis."],
    )
    (BASE_DIR / "t03_hamza.docx").write_bytes(hamza_docx)

    (BASE_DIR / "t04_noor.txt").write_text("\n\n".join(ESSAY_DP_PARAS), encoding="utf-8")
    usman_docx = _build_styled_docx(
        heading="Dynamic Programming Study.",
        paragraphs=ESSAY_DP_PARAS,
        table_rows=[("1", "100"), ("2", "98")],
    )
    (BASE_DIR / "t05_usman.docx").write_bytes(usman_docx)

    (BASE_DIR / "t06_ayesha.txt").write_text("\n\n".join(ESSAY_BTREE_PARAS), encoding="utf-8")
    (BASE_DIR / "t07_bilal.docx").write_bytes(
        _build_styled_docx(heading="Bloom Filter Overview.", paragraphs=ESSAY_BLOOM_PARAS)
    )
    (BASE_DIR / "t08_omar.txt").write_text(
        "Short draft summary incomplete for evaluation. Only a few content words appear here.",
        encoding="utf-8",
    )

    # New scenarios (t09..t18)
    single_para = ESSAY_HASH_HEADING + " " + " ".join(ESSAY_HASH_PARAS)
    (BASE_DIR / "t09_commas.txt").write_text(single_para.replace(".", ","), encoding="utf-8")
    (BASE_DIR / "t10_uppercase.txt").write_text(
        "".join(ch for ch in single_para.upper() if ch.isalnum() or ch.isspace()),
        encoding="utf-8",
    )
    (BASE_DIR / "t11_synonym10.txt").write_text(_swap_synonyms_10pct(ali_body), encoding="utf-8")

    reordered_filler = [
        p + " Additional classroom benchmarks verify consistent scaling behavior under load."
        for p in reversed(ESSAY_HASH_PARAS)
    ]
    (BASE_DIR / "t12_reordered_filler.txt").write_text(
        ESSAY_HASH_HEADING + "\n\n" + "\n\n".join(reordered_filler),
        encoding="utf-8",
    )

    # Three-file transitive chain across .txt and .docx (share 5 paragraphs between neighbors)
    (BASE_DIR / "t13_chain1.txt").write_text("\n\n".join(CHAIN_PART_A[:3] + CHAIN_PART_B), encoding="utf-8")
    (BASE_DIR / "t14_chain2.txt").write_text("\n\n".join(CHAIN_PART_B + CHAIN_PART_C), encoding="utf-8")
    (BASE_DIR / "t15_chain3.docx").write_bytes(
        _build_styled_docx(heading="Network Flow Analysis.", paragraphs=CHAIN_PART_C + REDBLACK_ESSAY[:3])
    )

    # Assignment question only, 1-definition overlap, and fully reworded essay
    (BASE_DIR / "t16_question_only.txt").write_text(PROMPT_TEXT + "\n", encoding="utf-8")
    (BASE_DIR / "t17_shared_def.txt").write_text(
        ESSAY_HASH_PARAS[0] + "\n\n" + "\n\n".join(REDBLACK_ESSAY),
        encoding="utf-8",
    )
    (BASE_DIR / "t18_reworded.txt").write_text(FULLY_REWORDED_ESSAY, encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"Generated 19 files in {BASE_DIR}")
