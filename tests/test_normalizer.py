"""Unit tests for engine.normalizer."""

from engine.file_loader import Submission
from engine.normalizer import normalize_all, normalize_submission


def _make_sub(sub_id: str, code: str) -> Submission:
    return Submission(id=sub_id, filename=f"{sub_id}.py", raw_text=code, lines=code.splitlines())


def test_renamed_variables_and_comments_produce_identical_tokens():
    code_a = '''
# Find maximum item
def find_largest(numbers):
    """Return max value."""
    biggest = numbers[0]
    for item in numbers:
        if item > biggest:
            biggest = item
    return biggest
'''
    code_b = '''
def get_max(arr):
    # Completely different comment
    best = arr[0]
    for val in arr:

        if val > best:   # inline comment
            best = val
    return best
'''
    nf_a, nf_b = normalize_all([_make_sub("a", code_a), _make_sub("b", code_b)])[0]
    assert nf_a.mode == "tokenize"
    assert nf_b.mode == "tokenize"
    assert nf_a.token_texts == nf_b.token_texts
    assert nf_a.token_ints == nf_b.token_ints
    assert [cl.text for cl in nf_a.cleaned_lines] == [cl.text for cl in nf_b.cleaned_lines]


def test_docstrings_removed_but_regular_strings_become_str():
    code = '''"""Module docstring."""
def greet():
    """Function docstring."""
    msg = "hello world"
    print(msg)
'''
    nf = normalize_submission(_make_sub("s1", code))
    texts = nf.token_texts
    assert texts.count("STR") == 1  # Only "hello world", docstrings removed
    assert "print" in texts  # Builtin preserved


def test_syntax_error_triggers_fallback_without_crashing():
    broken_code = """
def broken(:
    x = "unclosed string
    for i in range(10):
        print(i)
"""
    nf = normalize_submission(_make_sub("broken", broken_code))
    assert nf.mode == "fallback"
    assert len(nf.tokens) > 0
    assert "for" in nf.token_texts
    assert "range" in nf.token_texts


def test_indentation_error_triggers_fallback():
    bad_indent = "def f():\n    x = 1\n  y = 2\n"
    nf = normalize_submission(_make_sub("bad_indent", bad_indent))
    assert nf.mode == "fallback"
    assert len(nf.tokens) > 0


def test_ignore_imports_flag():
    code = "import os\nfrom math import sqrt\nx = sqrt(16)\n"
    nf_keep = normalize_submission(_make_sub("s1", code), ignore_imports=False)
    nf_drop = normalize_submission(_make_sub("s1", code), ignore_imports=True)
    assert "import" in nf_keep.token_texts
    assert "import" not in nf_drop.token_texts
    assert "from" not in nf_drop.token_texts


def test_cleaned_tokens_track_original_line_numbers():
    code = "# comment line 1\nx = 42\ny = 'abc'\n"
    nf = normalize_submission(_make_sub("s1", code))
    assert nf.tokens[0].line == 2
    assert nf.tokens[-1].line == 3
