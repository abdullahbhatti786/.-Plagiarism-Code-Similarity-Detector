"""Unit and integration tests for the hand-coded C-style single-pass lexer."""

from engine.file_loader import Submission, load_uploaded_items
from engine.lexers.c_like import normalize_c_like
from engine.report import analyze_submissions


def _make_sub(file_id: str, filename: str, language: str, text: str) -> Submission:
    return Submission(
        file_id,
        filename,
        text,
        text.replace("\r\n", "\n").split("\n"),
        language=language,
        kind="code",
        extension="." + filename.rsplit(".", 1)[-1],
    )


def test_comments_stripped_and_line_numbers_preserved():
    src = """// single line comment
int alpha = 10;
/* multi
   line
   comment */
int beta = alpha + 20;
"""
    sub = _make_sub("f1", "a.cpp", "cpp", src)
    norm = normalize_c_like(sub, "cpp")

    assert norm.mode == "lexer"
    texts = [t.text for t in norm.tokens]
    lines = [t.line for t in norm.tokens]

    # Comments completely absent; variables become ID, numbers become NUM
    assert "comment" not in " ".join(texts)
    assert texts == ["int", "ID", "=", "NUM", ";", "int", "ID", "=", "ID", "+", "NUM", ";"]
    # Line 2 for first statement, line 6 for statement after 3-line block comment
    assert lines[:5] == [2, 2, 2, 2, 2]
    assert lines[5:] == [6, 6, 6, 6, 6, 6, 6]


def test_cpp_raw_strings_and_digit_separators():
    src = """int main() {
    std::string raw = R"delim(line1
    "quoted"
    line3)delim";
    long big = 1'000'000ULL;
    double hex = 0x1A_F;
    return 0;
}
"""
    sub = _make_sub("f1", "raw.cpp", "cpp", src)
    norm = normalize_c_like(sub, "cpp")

    assert norm.mode == "lexer"
    tok_texts = [t.text for t in norm.tokens]
    assert tok_texts.count("STR") == 1
    assert tok_texts.count("NUM") >= 3  # 1'000'000ULL, 0x1A_F, 0
    # After 3-line raw string (lines 2..4), `long` must be on line 5
    long_tok = next(t for t in norm.tokens if t.text == "long")
    assert long_tok.line == 5


def test_js_template_literals_and_regex_heuristic():
    src = """function check(items) {
    const msg = `hello ${items.length}
world`;
    const pat = /foo[a/b]+/gi;
    const div = items.length / 2;
    return pat.test(msg);
}
"""
    sub = _make_sub("f1", "app.js", "javascript", src)
    norm = normalize_c_like(sub, "javascript")

    assert norm.mode == "lexer"
    toks = [t.text for t in norm.tokens]
    # Template literal -> single STR on line 2, regex -> single STR, division keeps `/`
    assert toks.count("STR") == 2
    assert "/" in toks
    # Line numbers stay aligned after multiline template literal (lines 2..3)
    pat_const = [t for t in norm.tokens if t.text == "const"][1]
    assert pat_const.line == 4


def test_per_language_keywords_builtins_and_import_dropping():
    cpp_src = """#include <iostream>
#include <vector>
#define MAX_N 100
using namespace std;

int main() {
    vector<int> vals;
    cout << vals.size() << endl;
    return 0;
}
"""
    cpp_drop = normalize_c_like(_make_sub("c1", "a.cpp", "cpp", cpp_src), "cpp", ignore_imports=True)
    cpp_keep = normalize_c_like(_make_sub("c2", "b.cpp", "cpp", cpp_src), "cpp", ignore_imports=False)

    drop_toks = [t.text for t in cpp_drop.tokens]
    keep_toks = [t.text for t in cpp_keep.tokens]
    assert "include" not in drop_toks and "namespace" not in drop_toks
    assert "cout" in drop_toks and "vector" in drop_toks and "endl" in drop_toks
    assert "#" in keep_toks and "using" in keep_toks

    java_src = """package edu.algo;
import java.util.Arrays;

public class Main {
    public static void main(String[] args) {
        System.out.println("ok");
    }
}
"""
    java_drop = normalize_c_like(_make_sub("j1", "Main.java", "java", java_src), "java", ignore_imports=True)
    j_toks = [t.text for t in java_drop.tokens]
    assert "package" not in j_toks and "import" not in j_toks
    assert "System" in j_toks and "println" in j_toks and "String" in j_toks

    js_src = """import fs from 'fs';
import 'side-effect';
export function run(x) {
    console.log(x);
}
"""
    js_drop = normalize_c_like(_make_sub("s1", "a.js", "javascript", js_src), "javascript", ignore_imports=True)
    s_toks = [t.text for t in js_drop.tokens]
    assert "import" not in s_toks and "from" not in s_toks
    assert "console" in s_toks and "log" in s_toks


def test_unterminated_constructs_fall_back_gracefully():
    bad_src = """int solve(int x) {
    char *s = "unterminated string
    int y = x + 1;
    /* unterminated comment
"""
    norm = normalize_c_like(_make_sub("b1", "bad.c", "c", bad_src), "c")
    assert norm.mode == "fallback"
    assert len(norm.tokens) > 0
    assert "int" in [t.text for t in norm.tokens]


def test_c_like_renaming_detection_and_cross_language_isolation():
    cpp_a = """#include <iostream>
using namespace std;
int binarySearch(int arr[], int n, int target) {
    int low = 0, high = n - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (arr[mid] == target) return mid;
        if (arr[mid] < target) low = mid + 1;
        else high = mid - 1;
    }
    return -1;
}
"""
    cpp_b = """#include <vector>
int findTarget(int nums[], int count, int goal) {
    int left = 0, right = count - 1;
    while (left <= right) {
        int center = left + (right - left) / 2;
        if (nums[center] == goal) return center;
        if (nums[center] < goal) left = center + 1;
        else right = center - 1;
    }
    return -1;
}
"""
    py_same_algo = """def binary_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = low + (high - low) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
"""
    files = [
        ("s1.cpp", cpp_a.encode("utf-8")),
        ("s2.cpp", cpp_b.encode("utf-8")),
        ("s3.py", py_same_algo.encode("utf-8")),
    ]
    subs, _, warnings = load_uploaded_items(files)
    assert warnings == []

    report = analyze_submissions(subs, threshold=0.55)
    assert len(report["languages"]) == 2
    # Only the two C++ files may be compared against each other; Python never compared with C++
    assert report["summary"]["total_possible_pairs"] == 1
    assert len(report["pairs"]) == 1
    pair = report["pairs"][0]
    assert pair["language"] == "cpp"
    assert pair["final_score"] >= 85.0
