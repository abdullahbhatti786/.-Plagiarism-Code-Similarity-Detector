"""Code normalizer and tokenizer for CodeSleuth.

Converts raw Python source code into a canonical token sequence so cosmetic
disguises (renamed variables, changed comments, altered docstrings, extra
whitespace) disappear while program logic (keywords, operators, indentation)
remains intact.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
import keyword
import re
import tokenize
from typing import TYPE_CHECKING, Optional

import config

if TYPE_CHECKING:
    from engine.file_loader import Submission


# Common Python built-in functions kept verbatim so standard idioms stay legible
COMMON_BUILTINS: frozenset[str] = frozenset(
    {
        "print",
        "len",
        "range",
        "input",
        "int",
        "str",
        "float",
        "list",
        "dict",
        "set",
        "sum",
        "min",
        "max",
        "sorted",
        "enumerate",
        "zip",
        "open",
        "abs",
        "round",
        "type",
    }
)

# Regex rules used when Python's tokenize module raises TokenError or IndentationError
_FALLBACK_TOKEN_RE = re.compile(
    r"""
    (?P<COMMENT>\#[^\n]*)
    |(?P<STRING>\"\"\"[\s\S]*?\"\"\"|\'\'\'[\s\S]*?\'\'\'|\"(?:\\.|[^\"\\\n])*\"|\'(?:\\.|[^\'\\\n])*\')
    |(?P<NUMBER>\b\d+(?:\.\d+)?\b)
    |(?P<NAME>\b[A-Za-z_][A-Za-z0-9_]*\b)
    |(?P<OP>==|!=|<=|>=|\*\*|//|<<|>>|->|[+\-*/%&|^~<>!=@]=?|[()\[\]{}.,:;])
    """,
    re.VERBOSE,
)


@dataclass
class CleanedToken:
    """Single normalized token paired with its 1-based original line number.

    Why: Lets Rabin-Karp operate on cleaned tokens while mapping matched windows
    back to exact lines in the student's original file.
    Time complexity: O(1) construction.
    """

    text: str
    line: int


@dataclass
class CleanedLine:
    """Normalized representation of a single non-empty code line for LCS.

    Why: Allows dynamic-programming LCS to compare line-level sequences quickly
    using precomputed hashes while remembering original line numbers.
    Time complexity: O(1) construction.
    """

    orig_line: int
    text: str
    line_hash: int


@dataclass
class NormalizedFile:
    """Complete normalized view of one Submission.

    Why: Bundles token stream, integer-encoded tokens, line hashes, and tokenizer
    mode in one clean structure passed to Rabin-Karp, Index, LCS, and UI.
    Time complexity: O(1) construction.
    """

    file_id: str
    filename: str
    tokens: list[CleanedToken]
    token_ints: list[int]
    cleaned_lines: list[CleanedLine]
    mode: str  # "tokenize" or "fallback"

    @property
    def token_texts(self) -> list[str]:
        """Return just the string form of each cleaned token.

        Why: Convenience helper for tests and cleaned-code inspection.
        Time complexity: O(N) where N is number of tokens.
        """
        return [tok.text for tok in self.tokens]

    @property
    def cleaned_text(self) -> str:
        """Render the normalized per-line code as readable text for the UI toggle.

        Why: Lets instructors inspect the normalized form side by side in pair view.
        Time complexity: O(L) where L is number of cleaned lines.
        """
        return "\n".join(f"{cl.orig_line:4d}: {cl.text}" for cl in self.cleaned_lines)


def _stable_line_hash(line_text: str) -> int:
    """Compute a deterministic polynomial hash for a cleaned line string.

    Why: Python's built-in hash() is randomized per process (PYTHONHASHSEED),
    whereas a deterministic hash keeps tests and saved runs reproducible.
    Time complexity: O(C) where C is the number of characters in line_text.
    """
    h = 0
    for ch in line_text:
        h = (h * 131 + ord(ch)) % config.MODULUS
    return h


def _normalize_name(name: str) -> str:
    """Keep Python keywords and common builtins; generalize all other identifiers.

    Why: Renaming variables or custom function names should produce identical tokens,
    while language structure (if, for, return, len, range) stays visible.
    Time complexity: O(1).
    """
    if keyword.iskeyword(name) or name in COMMON_BUILTINS:
        return name
    return "ID"


def _tokenize_with_stdlib(
    raw_text: str,
    max_line: int,
    ignore_imports: bool,
) -> list[CleanedToken]:
    """Tokenize and normalize Python source using Python's built-in tokenize module.

    Why: Accurately distinguishes comments, multi-line strings/docstrings, INDENT/DEDENT,
    and identifiers according to Python grammar without executing code.
    Time complexity: O(N) where N is the character count of raw_text.
    """
    raw_tokens = list(tokenize.generate_tokens(io.StringIO(raw_text).readline))

    # First pass: collect meaningful tokens while stripping comments/NL/ENCODING/ENDMARKER
    # and detecting standalone string expressions (docstrings) and import lines.
    cleaned: list[CleanedToken] = []
    at_statement_start = True
    skip_import_statement = False
    paren_depth = 0  # Tracks (), [], {} so multi-line imports are skipped completely

    # Look ahead to check if a STRING token is immediately followed by end of statement
    meaningful_indices = [
        idx
        for idx, tok in enumerate(raw_tokens)
        if tok.type not in (tokenize.COMMENT, tokenize.NL, tokenize.ENCODING, tokenize.ENDMARKER)
    ]

    for pos, idx in enumerate(meaningful_indices):
        tok = raw_tokens[idx]
        tok_type = tok.type
        tok_str = tok.string
        line_no = max(1, min(tok.start[0], max_line))

        # Track bracket nesting for multi-line statements
        if tok_type == tokenize.OP and tok_str in ("(", "[", "{"):
            paren_depth += 1
        elif tok_type == tokenize.OP and tok_str in (")", "]", "}"):
            paren_depth = max(0, paren_depth - 1)

        if tok_type == tokenize.NEWLINE:
            # Logical Python line ended; reset statement-level flags
            at_statement_start = True
            skip_import_statement = False
            continue

        if tok_type == tokenize.INDENT:
            cleaned.append(CleanedToken(text="INDENT", line=line_no))
            at_statement_start = True
            continue

        if tok_type == tokenize.DEDENT:
            cleaned.append(CleanedToken(text="DEDENT", line=line_no))
            at_statement_start = True
            continue

        # Detect and optionally drop `import ...` or `from ... import ...` statements
        if ignore_imports and at_statement_start and tok_type == tokenize.NAME and tok_str in ("import", "from"):
            skip_import_statement = True
            at_statement_start = False
            continue

        if skip_import_statement:
            continue

        # Detect docstrings: a STRING token sitting alone as an entire statement
        if at_statement_start and tok_type == tokenize.STRING and paren_depth == 0:
            next_tok = (
                raw_tokens[meaningful_indices[pos + 1]]
                if pos + 1 < len(meaningful_indices)
                else None
            )
            if next_tok is None or next_tok.type in (tokenize.NEWLINE, tokenize.DEDENT):
                # Standalone string expression (module/class/function docstring) -> skip
                at_statement_start = False
                continue

        at_statement_start = False

        if tok_type == tokenize.NAME:
            cleaned.append(CleanedToken(text=_normalize_name(tok_str), line=line_no))
        elif tok_type == tokenize.NUMBER:
            cleaned.append(CleanedToken(text="NUM", line=line_no))
        elif tok_type == tokenize.STRING:
            cleaned.append(CleanedToken(text="STR", line=line_no))
        elif tok_type == tokenize.OP:
            # Ignore standalone semicolon separators; keep all meaningful operators/delimiters
            if tok_str != ";":
                cleaned.append(CleanedToken(text=tok_str, line=line_no))

    return cleaned


def _tokenize_fallback(raw_text: str, ignore_imports: bool) -> list[CleanedToken]:
    """Regex-based fallback tokenizer for files with syntax or indentation errors.

    Why: Ensures broken or partial student submissions never crash the pipeline.
    Time complexity: O(N) where N is the character count of raw_text.
    """
    cleaned: list[CleanedToken] = []
    lines = raw_text.splitlines()
    for line_no, line_text in enumerate(lines, start=1):
        stripped = line_text.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ignore_imports and (stripped.startswith("import ") or stripped.startswith("from ")):
            continue
        # Skip obvious single-line docstrings in fallback mode
        if (stripped.startswith('"""') and stripped.endswith('"""') and len(stripped) >= 6) or (
            stripped.startswith("'''") and stripped.endswith("'''") and len(stripped) >= 6
        ):
            continue

        for match in _FALLBACK_TOKEN_RE.finditer(line_text):
            kind = match.lastgroup
            val = match.group()
            if kind == "COMMENT":
                continue
            elif kind == "STRING":
                cleaned.append(CleanedToken(text="STR", line=line_no))
            elif kind == "NUMBER":
                cleaned.append(CleanedToken(text="NUM", line=line_no))
            elif kind == "NAME":
                cleaned.append(CleanedToken(text=_normalize_name(val), line=line_no))
            elif kind == "OP":
                cleaned.append(CleanedToken(text=val, line=line_no))
    return cleaned


def _build_cleaned_lines(tokens: list[CleanedToken]) -> list[CleanedLine]:
    """Group normalized non-INDENT/DEDENT tokens into per-line strings with hashes.

    Why: Excluding INDENT/DEDENT from line strings prevents inserted filler lines
    from shifting indentation markers onto adjacent lines during LCS comparison.
    Time complexity: O(T) where T is the number of cleaned tokens.
    """
    grouped: dict[int, list[str]] = {}
    for tok in tokens:
        if tok.text in ("INDENT", "DEDENT"):
            continue
        grouped.setdefault(tok.line, []).append(tok.text)

    cleaned_lines: list[CleanedLine] = []
    for line_no in sorted(grouped.keys()):
        line_text = " ".join(grouped[line_no])
        cleaned_lines.append(
            CleanedLine(
                orig_line=line_no,
                text=line_text,
                line_hash=_stable_line_hash(line_text),
            )
        )
    return cleaned_lines


def normalize_submission(
    submission: Submission,
    ignore_imports: Optional[bool] = None,
) -> NormalizedFile:
    """Normalize a single Submission into cleaned tokens and cleaned lines.

    Why: Separates per-file normalization from building the shared vocabulary.
    Time complexity: O(N) where N is the length of submission.raw_text.
    """
    drop_imports = config.IGNORE_IMPORTS if ignore_imports is None else ignore_imports
    max_line = max(1, len(submission.lines))

    try:
        tokens = _tokenize_with_stdlib(submission.raw_text, max_line, drop_imports)
        mode = "tokenize"
    except (tokenize.TokenError, IndentationError):
        tokens = _tokenize_fallback(submission.raw_text, drop_imports)
        mode = "fallback"

    cleaned_lines = _build_cleaned_lines(tokens)
    return NormalizedFile(
        file_id=submission.id,
        filename=submission.filename,
        tokens=tokens,
        token_ints=[],
        cleaned_lines=cleaned_lines,
        mode=mode,
    )


def build_shared_vocabulary(
    normalized_files: list[NormalizedFile],
) -> dict[str, int]:
    """Build one shared token->int vocabulary and populate token_ints on all files.

    Why: Rabin-Karp rolling hashing operates on integers, so every identical
    normalized token must map to the exact same integer across all submissions.
    Time complexity: O(T) where T is the sum of tokens across all files.
    """
    vocab: dict[str, int] = {}
    next_id = 1  # Start at 1 so no token hashes to 0

    for nf in normalized_files:
        ints: list[int] = []
        for tok in nf.tokens:
            if tok.text not in vocab:
                vocab[tok.text] = next_id
                next_id += 1
            ints.append(vocab[tok.text])
        nf.token_ints = ints

    return vocab


def normalize_all(
    submissions: list[Submission],
    template: Optional[Submission] = None,
    ignore_imports: Optional[bool] = None,
) -> tuple[list[NormalizedFile], Optional[NormalizedFile], dict[str, int]]:
    """Normalize all student submissions and an optional template with one vocabulary.

    Why: Guarantees template and student files share identical integer token IDs.
    Time complexity: O(T) where T is total source characters across all files.
    """
    normalized_students = [
        normalize_submission(sub, ignore_imports=ignore_imports) for sub in submissions
    ]
    normalized_template = (
        normalize_submission(template, ignore_imports=ignore_imports) if template else None
    )

    all_files = list(normalized_students)
    if normalized_template is not None:
        all_files.append(normalized_template)

    vocab = build_shared_vocabulary(all_files)
    return normalized_students, normalized_template, vocab
