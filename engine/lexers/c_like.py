"""Hand-coded single-pass lexical normalizer for C, C++, Java, and JavaScript.

Tokens are extracted by scanning characters once left-to-right (O(n) time) with
explicit state tracking for comments, strings, raw strings, template literals,
JS regex literals, numbers, keywords, and preprocessor/import directives.
"""

from __future__ import annotations

import unicodedata
from typing import TYPE_CHECKING

import config
from engine.normalizer import CleanedLine, CleanedToken, NormalizedFile, _stable_line_hash

if TYPE_CHECKING:
    from engine.file_loader import Submission


# Language-specific reserved keywords kept verbatim during normalization
LANGUAGE_KEYWORDS: dict[str, frozenset[str]] = {
    "c": frozenset({
        "auto", "break", "case", "char", "const", "continue", "default", "do",
        "double", "else", "enum", "extern", "float", "for", "goto", "if",
        "inline", "int", "long", "register", "restrict", "return", "short",
        "signed", "sizeof", "static", "struct", "switch", "typedef", "union",
        "unsigned", "void", "volatile", "while", "_Alignas", "_Alignof",
        "_Atomic", "_Bool", "_Complex", "_Generic", "_Imaginary", "_Noreturn",
        "_Static_assert", "_Thread_local", "true", "false", "NULL",
    }),
    "cpp": frozenset({
        "alignas", "alignof", "and", "and_eq", "asm", "auto", "bitand", "bitor",
        "bool", "break", "case", "catch", "char", "char8_t", "char16_t",
        "char32_t", "class", "compl", "concept", "const", "consteval",
        "constexpr", "constinit", "const_cast", "continue", "co_await",
        "co_return", "co_yield", "decltype", "default", "delete", "do",
        "double", "dynamic_cast", "else", "enum", "explicit", "export",
        "extern", "false", "float", "for", "friend", "goto", "if", "inline",
        "int", "long", "mutable", "namespace", "new", "noexcept", "not",
        "not_eq", "nullptr", "operator", "or", "or_eq", "private", "protected",
        "public", "register", "reinterpret_cast", "requires", "return",
        "short", "signed", "sizeof", "static", "static_assert", "static_cast",
        "struct", "switch", "template", "this", "thread_local", "throw",
        "true", "try", "typedef", "typeid", "typename", "union", "unsigned",
        "using", "virtual", "void", "volatile", "wchar_t", "while", "xor",
        "xor_eq", "override", "final", "NULL",
    }),
    "java": frozenset({
        "abstract", "assert", "boolean", "break", "byte", "case", "catch",
        "char", "class", "const", "continue", "default", "do", "double",
        "else", "enum", "extends", "final", "finally", "float", "for", "goto",
        "if", "implements", "import", "instanceof", "int", "interface", "long",
        "native", "new", "package", "private", "protected", "public", "return",
        "short", "static", "strictfp", "super", "switch", "synchronized",
        "this", "throw", "throws", "transient", "try", "var", "void",
        "volatile", "while", "true", "false", "null", "record", "sealed",
        "permits", "yield",
    }),
    "javascript": frozenset({
        "async", "await", "break", "case", "catch", "class", "const",
        "continue", "debugger", "default", "delete", "do", "else", "enum",
        "export", "extends", "false", "finally", "for", "from", "function",
        "if", "implements", "import", "in", "instanceof", "interface", "let",
        "new", "null", "of", "package", "private", "protected", "public",
        "return", "static", "super", "switch", "this", "throw", "true", "try",
        "typeof", "undefined", "var", "void", "while", "with", "yield", "NaN",
        "Infinity", "as",
    }),
}

# Language-specific standard library/API names kept verbatim
LANGUAGE_BUILTINS: dict[str, frozenset[str]] = {
    "c": frozenset({
        "printf", "scanf", "fprintf", "fscanf", "sprintf", "sscanf",
        "snprintf", "malloc", "calloc", "realloc", "free", "memcpy",
        "memmove", "memset", "memcmp", "strlen", "strcmp", "strncmp",
        "strcpy", "strncpy", "strcat", "qsort", "bsearch", "fopen", "fclose",
        "fread", "fwrite", "fgets", "fputs", "getchar", "putchar", "exit",
        "abort", "atoi", "atof", "strtol", "abs", "main", "size_t", "FILE",
    }),
    "cpp": frozenset({
        "std", "cout", "cin", "cerr", "clog", "endl", "vector", "string",
        "map", "unordered_map", "set", "unordered_set", "pair", "tuple",
        "array", "deque", "list", "queue", "stack", "priority_queue", "sort",
        "find", "begin", "end", "size", "empty", "push_back", "pop_back",
        "push", "pop", "insert", "erase", "clear", "make_pair", "swap", "min",
        "max", "abs", "printf", "scanf", "main", "size_t", "int64_t",
        "uint64_t", "int32_t",
    }),
    "java": frozenset({
        "System", "out", "in", "err", "println", "print", "printf", "String",
        "Integer", "Double", "Boolean", "Character", "Long", "Object", "Math",
        "Arrays", "Collections", "List", "ArrayList", "LinkedList", "Map",
        "HashMap", "TreeMap", "Set", "HashSet", "Queue", "Stack", "Scanner",
        "BufferedReader", "InputStreamReader", "StringBuilder", "Exception",
        "RuntimeException", "Override", "length", "size", "add", "get", "put",
        "contains", "remove", "equals", "toString", "compareTo", "main", "args",
    }),
    "javascript": frozenset({
        "console", "log", "warn", "error", "Math", "Array", "Object", "String",
        "Number", "Boolean", "Map", "Set", "WeakMap", "WeakSet", "Promise",
        "JSON", "parse", "stringify", "parseInt", "parseFloat", "isNaN",
        "isFinite", "Date", "RegExp", "Error", "TypeError", "length", "push",
        "pop", "shift", "unshift", "slice", "splice", "map", "filter",
        "reduce", "forEach", "find", "includes", "indexOf", "join", "split",
        "sort", "keys", "values", "entries", "setTimeout", "setInterval",
        "fetch", "require", "module", "exports",
    }),
}

_MULTI_OPS: tuple[str, ...] = (
    ">>>=", "===", "!==", "<<=", ">>=", ">>>", "<=>", "->*", "->","...",
    "::", "++", "--", "<<", ">>", "<=", ">=", "==", "!=", "&&", "||",
    "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "=>", "??", "?.",
)

_SINGLE_OPS: frozenset[str] = frozenset("+-*/%=<>!&|^~?:;,()[]{}.#@")

_REGEX_PRECEDING_OPS: frozenset[str] = frozenset({
    "=", "+", "-", "*", "/", "%", "!", "&", "|", "^", "~", "<", ">", "?", ":",
    ",", ";", "(", "[", "{", "=>", "==", "===", "!=", "!==", "<=", ">=",
    "&&", "||", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "??",
})

_REGEX_PRECEDING_KEYWORDS: frozenset[str] = frozenset({
    "return", "typeof", "void", "delete", "throw", "case", "in", "of",
    "await", "yield", "new", "else", "do",
})

_DROP_DIRECTIVES: frozenset[str] = frozenset({"include", "define", "pragma"})


def _is_ident_start(ch: str) -> bool:
    """Return True if a character can begin a C-like identifier.

    Why: Keeps identifier scanning modular without slow regex backtracking.
    Time complexity: O(1).
    """
    return ch.isalpha() or ch == "_" or ch == "$"


def _is_ident_part(ch: str) -> bool:
    """Return True if a character can continue a C-like identifier.

    Why: Shared character predicate for single-pass scanning.
    Time complexity: O(1).
    """
    return ch.isalnum() or ch == "_" or ch == "$"


def _can_start_js_regex(prev_kind: str | None, prev_raw: str | None) -> bool:
    """Heuristic deciding whether `/` in JavaScript begins a regex literal.

    Why: Avoids misreading division (`a / b`) as a regex while recognizing
    patterns after operators, delimiters, or prefix keywords like `return`.
    Time complexity: O(1).
    """
    if prev_kind is None:
        return True
    if prev_kind == "op" and prev_raw in _REGEX_PRECEDING_OPS:
        return True
    if prev_kind == "kw" and prev_raw in _REGEX_PRECEDING_KEYWORDS:
        return True
    return False


def _scan_raw_string(text: str, start: int, line: int) -> tuple[int, int, bool]:
    """Scan a C++ raw string starting at the `"` of `R"delim(...)delim"`.

    Why: Raw strings ignore backslash escapes and can span multiple lines, so a
    dedicated scanner preserves exact token line numbers afterward.
    Time complexity: O(L) where L is the raw string length.
    """
    n = len(text)
    i = start + 1
    delim_chars: list[str] = []
    while i < n and len(delim_chars) <= 16:
        ch = text[i]
        if ch == "(":
            break
        if ch in (" ", "\t", "\r", "\n", "\\", ")"):
            return start, line, True
        delim_chars.append(ch)
        i += 1
    if i >= n or text[i] != "(":
        return start, line, True

    closing = ")" + "".join(delim_chars) + '"'
    i += 1
    cur_line = line
    while i < n:
        if text.startswith(closing, i):
            return i + len(closing), cur_line, False
        if text[i] == "\n":
            cur_line += 1
        i += 1
    return n, cur_line, True


def _scan_template_literal(text: str, start: int, line: int) -> tuple[int, int, bool]:
    """Scan a JavaScript backtick template literal `` `...` `` cleanly.

    Why: Template literals may span lines and contain `${...}` expressions with
    nested braces or quotes; tracking `${...}` depth avoids early termination.
    Time complexity: O(L) where L is the template literal length.
    """
    n = len(text)
    i = start + 1
    cur_line = line
    expr_depth = 0

    while i < n:
        ch = text[i]
        if ch == "\\":
            if i + 1 < n and text[i + 1] == "\n":
                cur_line += 1
            i += 2
            continue
        if expr_depth == 0:
            if ch == "`":
                return i + 1, cur_line, False
            if ch == "$" and i + 1 < n and text[i + 1] == "{":
                expr_depth = 1
                i += 2
                continue
        else:
            if ch == "{":
                expr_depth += 1
            elif ch == "}":
                expr_depth -= 1
            elif ch in ('"', "'"):
                quote = ch
                i += 1
                while i < n and text[i] != quote:
                    if text[i] == "\\":
                        if i + 1 < n and text[i + 1] == "\n":
                            cur_line += 1
                        i += 2
                        continue
                    if text[i] == "\n":
                        cur_line += 1
                    i += 1
        if ch == "\n":
            cur_line += 1
        i += 1
    return n, cur_line, True


def _scan_quoted_literal(text: str, start: int, quote: str, line: int) -> tuple[int, int, bool]:
    """Scan a single- or double-quoted string/char literal handling escapes.

    Why: Counts escaped newlines accurately and flags unterminated literals so
    syntax mistakes trigger safe fallback mode instead of crashing.
    Time complexity: O(L) where L is the literal length.
    """
    n = len(text)
    i = start + 1
    cur_line = line
    while i < n:
        ch = text[i]
        if ch == "\\":
            if i + 1 < n:
                if text[i + 1] == "\n":
                    cur_line += 1
                i += 2
                continue
            return n, cur_line, True
        if ch == quote:
            return i + 1, cur_line, False
        if ch == "\n":
            # Unescaped newline inside normal string/char literal is unterminated
            return i, cur_line, True
        i += 1
    return n, cur_line, True


def _scan_js_regex(text: str, start: int) -> int | None:
    """Try to scan a same-line JavaScript regex literal `/pattern/flags`.

    Why: Only commits when a closing `/` appears on the same line, so false
    positives fall back cleanly to ordinary `/` division tokenization.
    Time complexity: O(L) where L is the candidate regex length.
    """
    n = len(text)
    i = start + 1
    in_class = False
    while i < n:
        ch = text[i]
        if ch == "\n" or ch == "\r":
            return None
        if ch == "\\":
            if i + 1 >= n or text[i + 1] in ("\n", "\r"):
                return None
            i += 2
            continue
        if ch == "[":
            in_class = True
        elif ch == "]" and in_class:
            in_class = False
        elif ch == "/" and not in_class:
            i += 1
            while i < n and text[i].isalpha():
                i += 1
            return i
        i += 1
    return None


def _scan_number(text: str, start: int, language: str) -> int:
    """Scan decimal, hex, binary, octal, or floating-point literals into `NUM`.

    Why: Handles digit separators (`_` in Java/JS, `'` in C++14), exponents,
    and numeric suffixes so constants normalize uniformly to `NUM`.
    Time complexity: O(L) where L is the numeric literal length.
    """
    n = len(text)
    i = start
    is_hex = False

    if text[i] == "0" and i + 1 < n and text[i + 1] in ("x", "X", "b", "B", "o", "O"):
        is_hex = text[i + 1] in ("x", "X")
        i += 2

    def _is_num_digit(c: str) -> bool:
        """Return True if c is a valid digit for the active numeric radix.

        Why: Shared predicate for decimal, hex, and separated numeric scanning.
        Time complexity: O(1).
        """
        if is_hex:
            return c in "0123456789abcdefABCDEF"
        return c.isdigit()

    while i < n:
        ch = text[i]
        if _is_num_digit(ch):
            i += 1
        elif ch == "_" and i + 1 < n and _is_num_digit(text[i + 1]):
            i += 1
        elif ch == "'" and language in ("cpp", "c") and i + 1 < n and _is_num_digit(text[i + 1]):
            i += 1
        else:
            break

    # Fractional part
    if i < n and text[i] == ".":
        # Avoid eating `1..toString` unless followed by digit or valid decimal
        if i + 1 >= n or text[i + 1] != ".":
            i += 1
            while i < n:
                ch = text[i]
                if _is_num_digit(ch):
                    i += 1
                elif ch == "_" and i + 1 < n and _is_num_digit(text[i + 1]):
                    i += 1
                elif ch == "'" and language in ("cpp", "c") and i + 1 < n and _is_num_digit(text[i + 1]):
                    i += 1
                else:
                    break

    # Exponent part (e/E for decimal, p/P for hex floats)
    if i < n and ((not is_hex and text[i] in ("e", "E")) or (is_hex and text[i] in ("p", "P"))):
        exp_pos = i + 1
        if exp_pos < n and text[exp_pos] in ("+", "-"):
            exp_pos += 1
        if exp_pos < n and text[exp_pos].isdigit():
            i = exp_pos
            while i < n and (text[i].isdigit() or text[i] in ("_", "'")):
                i += 1

    # Numeric suffixes (e.g., ULL, f, L, n for BigInt)
    while i < n and text[i] in ("u", "U", "l", "L", "f", "F", "n"):
        i += 1
    return i


def _strip_ignored_imports(
    raw_tokens: list[tuple[str, str, str, int]],
    language: str,
) -> list[tuple[str, str, int]]:
    """Filter preprocessor headers and import/package boilerplate when enabled.

    Why: Boilerplate `#include`, `using namespace`, `import`, and `package`
    headers vary little across assignments and would create false matches.
    Time complexity: O(T) over T scanned tokens.
    """
    filtered: list[tuple[str, str, int]] = []
    n = len(raw_tokens)
    i = 0

    while i < n:
        kind, raw, norm, line = raw_tokens[i]

        # C / C++ preprocessor directives (`#include`, `#define`, `#pragma`)
        if language in ("c", "cpp") and kind == "op" and raw == "#":
            # Only treat `#` at the start of its line as a directive
            at_line_start = (i == 0) or (raw_tokens[i - 1][3] != line)
            if at_line_start and i + 1 < n and raw_tokens[i + 1][1] in _DROP_DIRECTIVES:
                # Skip all tokens belonging to this directive's logical line;
                # note multiline directives already got flagged or stopped at newline
                directive_line = line
                while i < n and raw_tokens[i][3] == directive_line:
                    i += 1
                continue

        # C++ `using namespace ... ;`
        if (
            language == "cpp"
            and kind == "kw"
            and raw == "using"
            and i + 1 < n
            and raw_tokens[i + 1][1] == "namespace"
        ):
            while i < n and raw_tokens[i][1] != ";":
                i += 1
            if i < n and raw_tokens[i][1] == ";":
                i += 1
            continue

        # Java `import ... ;` and `package ... ;`
        if language == "java" and kind == "kw" and raw in ("import", "package"):
            while i < n and raw_tokens[i][1] != ";":
                i += 1
            if i < n and raw_tokens[i][1] == ";":
                i += 1
            continue

        # JavaScript ES6 `import ...` statements (skip dynamic `import(...)`)
        if language == "javascript" and kind == "kw" and raw == "import":
            next_raw = raw_tokens[i + 1][1] if i + 1 < n else ""
            if next_raw not in ("(", "."):
                start_line = line
                # Consume either until `;` or until end of import statement
                has_from = False
                j = i + 1
                while j < n:
                    tok_raw = raw_tokens[j][1]
                    if tok_raw == "from":
                        has_from = True
                    if tok_raw == ";":
                        j += 1
                        break
                    # Bare side-effect import: `import "x"` without `;`
                    if raw_tokens[j][0] == "str" and not has_from and raw_tokens[j][3] == start_line:
                        if j + 1 < n and raw_tokens[j + 1][1] == ";":
                            j += 2
                        else:
                            j += 1
                        break
                    # `from "mod"` without semicolon stops right after the module string
                    if has_from and raw_tokens[j][0] == "str":
                        if j + 1 < n and raw_tokens[j + 1][1] == ";":
                            j += 2
                        else:
                            j += 1
                        break
                    if raw_tokens[j][3] > start_line and not has_from and tok_raw not in ("{", "}", "*", ",", "as"):
                        # Unterminated multiline import statement safety break
                        break
                    j += 1
                i = j
                continue

        filtered.append((norm, raw, line))
        i += 1

    return filtered


def _build_cleaned_lines(tokens: list[CleanedToken]) -> list[CleanedLine]:
    """Group cleaned tokens by original 1-based line number and hash each line.

    Why: Produces the exact `CleanedLine` representation consumed by LCS and
    the side-by-side matching-block extractor without changing downstream code.
    Time complexity: O(T) over T tokens.
    """
    lines_map: dict[int, list[str]] = {}
    for tok in tokens:
        lines_map.setdefault(tok.line, []).append(tok.text)

    cleaned_lines: list[CleanedLine] = []
    for line_no in sorted(lines_map):
        line_text = " ".join(lines_map[line_no])
        cleaned_lines.append(
            CleanedLine(
                orig_line=line_no,
                text=line_text,
                line_hash=_stable_line_hash(line_text),
            )
        )
    return cleaned_lines


def normalize_c_like(
    submission: "Submission",
    language: str,
    ignore_imports: bool | None = None,
) -> NormalizedFile:
    """Scan and normalize a C, C++, Java, or JavaScript submission in one pass.

    Why: Converts source code into structural tokens (`ID`, `NUM`, `STR`, plus
    language keywords and standard names) so identifier renaming, comments, and
    formatting do not evade similarity detection.
    Time complexity: O(N) single pass over N source characters.
    """
    if language not in LANGUAGE_KEYWORDS:
        raise ValueError(f"Unsupported C-like language: {language}")

    if ignore_imports is None:
        profile = config.LANGUAGE_PROFILES.get(language, {})
        ignore_imports = bool(profile.get("ignore_imports", True))

    keywords = LANGUAGE_KEYWORDS[language]
    builtins = LANGUAGE_BUILTINS[language]
    text = submission.raw_text.replace("\r\n", "\n").replace("\r", "\n")

    raw_tokens: list[tuple[str, str, str, int]] = []
    n = len(text)
    i = 0
    line = 1
    had_error = False
    prev_kind: str | None = None
    prev_raw: str | None = None

    while i < n:
        ch = text[i]

        # Skip horizontal whitespace
        if ch in (" ", "\t", "\f", "\v"):
            i += 1
            continue

        # Newline
        if ch == "\n":
            line += 1
            i += 1
            continue

        # C/C++ preprocessor `#include` / `#define` line continuation check:
        # handled naturally because directive tokens on continuation lines can
        # be marked on the same logical line if backslash-newline precedes them.
        if (
            language in ("c", "cpp")
            and ignore_imports
            and ch == "#"
            and (not raw_tokens or raw_tokens[-1][3] != line)
        ):
            # Peek directive keyword after `#` and optional spaces/tabs
            j = i + 1
            while j < n and text[j] in (" ", "\t"):
                j += 1
            k = j
            while k < n and text[k].isalpha():
                k += 1
            directive = text[j:k]
            if directive in _DROP_DIRECTIVES:
                # Advance to end of logical line (supporting `\` continuation)
                while i < n:
                    if text[i] == "\\" and i + 1 < n and text[i + 1] == "\n":
                        line += 1
                        i += 2
                        continue
                    if text[i] == "\n":
                        break
                    i += 1
                continue

        # Single-line comment `// ...`
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue

        # Multi-line comment `/* ... */`
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            closed = False
            while i < n:
                if text[i] == "*" and i + 1 < n and text[i + 1] == "/":
                    i += 2
                    closed = True
                    break
                if text[i] == "\n":
                    line += 1
                i += 1
            if not closed:
                had_error = True
            continue

        # JavaScript regex literal `/pattern/flags`
        if language == "javascript" and ch == "/" and _can_start_js_regex(prev_kind, prev_raw):
            end_pos = _scan_js_regex(text, i)
            if end_pos is not None:
                raw_tokens.append(("str", text[i:end_pos], "STR", line))
                prev_kind, prev_raw = "str", "STR"
                i = end_pos
                continue

        # C++ raw string literals: R"(...)", u8R"(...)", LR"(...)", uR"(...)", UR"(...)"
        if language == "cpp":
            raw_quote_pos = -1
            if text.startswith('R"', i):
                raw_quote_pos = i + 1
            elif text.startswith('u8R"', i):
                raw_quote_pos = i + 3
            elif len(text) > i + 2 and text[i] in ("L", "u", "U") and text.startswith('R"', i + 1):
                raw_quote_pos = i + 2
            if raw_quote_pos != -1:
                start_line = line
                end_pos, new_line, err = _scan_raw_string(text, raw_quote_pos, line)
                if not err:
                    raw_tokens.append(("str", text[i:end_pos], "STR", start_line))
                    prev_kind, prev_raw = "str", "STR"
                    i = end_pos
                    line = new_line
                    continue
                # If raw string failed to find valid delimiter `(`, mark error and fall through safely
                if end_pos > raw_quote_pos:
                    had_error = True
                    raw_tokens.append(("str", text[i:end_pos], "STR", start_line))
                    prev_kind, prev_raw = "str", "STR"
                    i = end_pos
                    line = new_line
                    continue

        # Prefixed C/C++ strings & chars: L"...", u"...", U"...", u8"...", L'...'
        if language in ("c", "cpp"):
            pref_len = 0
            if text.startswith(('u8"', "u8'"), i):
                pref_len = 2
            elif i + 1 < n and text[i] in ("L", "u", "U") and text[i + 1] in ('"', "'"):
                pref_len = 1
            if pref_len:
                quote = text[i + pref_len]
                start_line = line
                end_pos, new_line, err = _scan_quoted_literal(text, i + pref_len, quote, line)
                if err:
                    had_error = True
                raw_tokens.append(("str", text[i:end_pos], "STR", start_line))
                prev_kind, prev_raw = "str", "STR"
                i = end_pos
                line = new_line
                continue

        # JavaScript template literals `` `...` ``
        if language == "javascript" and ch == "`":
            start_line = line
            end_pos, new_line, err = _scan_template_literal(text, i, line)
            if err:
                had_error = True
            raw_tokens.append(("str", text[i:end_pos], "STR", start_line))
            prev_kind, prev_raw = "str", "STR"
            i = end_pos
            line = new_line
            continue

        # Standard string or char literal
        if ch in ('"', "'"):
            start_line = line
            end_pos, new_line, err = _scan_quoted_literal(text, i, ch, line)
            if err:
                had_error = True
            raw_tokens.append(("str", text[i:end_pos], "STR", start_line))
            prev_kind, prev_raw = "str", "STR"
            i = end_pos
            line = new_line
            continue

        # Numeric literal (digits or `.5`)
        if ch.isdigit() or (ch == "." and i + 1 < n and text[i + 1].isdigit()):
            end_pos = _scan_number(text, i, language)
            raw_tokens.append(("num", text[i:end_pos], "NUM", line))
            prev_kind, prev_raw = "num", "NUM"
            i = end_pos
            continue

        # Identifier, keyword, or standard builtin
        if _is_ident_start(ch):
            j = i + 1
            while j < n and _is_ident_part(text[j]):
                j += 1
            ident = unicodedata.normalize("NFKC", text[i:j])
            if ident in keywords:
                raw_tokens.append(("kw", ident, ident, line))
                prev_kind, prev_raw = "kw", ident
            elif ident in builtins:
                raw_tokens.append(("builtin", ident, ident, line))
                prev_kind, prev_raw = "builtin", ident
            else:
                raw_tokens.append(("id", ident, "ID", line))
                prev_kind, prev_raw = "id", "ID"
            i = j
            continue

        # Multi-character operators
        matched_op = None
        for op in _MULTI_OPS:
            if text.startswith(op, i):
                matched_op = op
                break
        if matched_op is not None:
            raw_tokens.append(("op", matched_op, matched_op, line))
            prev_kind, prev_raw = "op", matched_op
            i += len(matched_op)
            continue

        # Single-character operators and punctuation (and backslash line splice)
        if ch in _SINGLE_OPS:
            raw_tokens.append(("op", ch, ch, line))
            prev_kind, prev_raw = "op", ch
            i += 1
            continue

        if ch == "\\":
            if i + 1 < n and text[i + 1] == "\n":
                line += 1
                i += 2
                continue
            raw_tokens.append(("op", ch, ch, line))
            prev_kind, prev_raw = "op", ch
            i += 1
            continue

        # Unusual / stray characters never crash the lexer; mark fallback mode
        had_error = True
        if not ch.isspace():
            raw_tokens.append(("op", ch, ch, line))
            prev_kind, prev_raw = "op", ch
        i += 1

    if ignore_imports:
        clean_pairs = _strip_ignored_imports(raw_tokens, language)
    else:
        clean_pairs = [(norm, raw, ln) for _, raw, norm, ln in raw_tokens]

    tokens = [CleanedToken(text=norm, line=ln) for norm, _, ln in clean_pairs]
    cleaned_lines = _build_cleaned_lines(tokens)
    mode = "fallback" if had_error else "lexer"

    return NormalizedFile(
        file_id=submission.id,
        filename=submission.filename,
        tokens=tokens,
        token_ints=[],
        cleaned_lines=cleaned_lines,
        mode=mode,
    )
