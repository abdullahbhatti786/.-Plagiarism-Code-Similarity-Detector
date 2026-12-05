"""Central configuration for CodeSleuth.

All tunable algorithm parameters, thresholds, upload limits, and file-type
rules live in this single module so they are easy to inspect, adjust, and
explain during a viva.
"""

import os

# Base directory of the CodeSleuth project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Directory where web scan results are persisted as JSON
RUNS_DIR = os.path.join(BASE_DIR, "runs")

# ---------------------------------------------------------------------------
# Fingerprinting (Rabin-Karp rolling hash)
# ---------------------------------------------------------------------------
# Number of consecutive cleaned tokens in one k-gram window
K = 7

# Large prime base larger than any realistic cleaned-token vocabulary size
BASE = 1_000_003

# Large 30-bit prime modulus to keep hash collisions rare
MODULUS = 1_000_000_007

# Cap repeated positions stored per (hash, file) to prevent degenerate loops
# or repeated boilerplate from distorting matching-block extraction
MAX_POSITIONS_PER_HASH = 5

# ---------------------------------------------------------------------------
# Common-code filtering & weighting
# ---------------------------------------------------------------------------
# Fingerprints appearing in more than 50% of files are considered natural/common
COMMON_RATIO = 0.5

# Only apply common-code filtering when at least this many files are scanned
COMMON_FILTER_MIN_FILES = 5

# Minimum number of *other* files a file must share 90%+ unfiltered fingerprints with
# to trigger a Mass Similarity Alert
COMMON_ALERT_MIN_FILES = 3

# Ratio of a file's unfiltered fingerprints shared with many others to trigger alert
MASS_SIMILARITY_RATIO = 0.90

# A shared fingerprint with document frequency <= RARE_DF_MAX counts as "rare"
RARE_DF_MAX = 3

# ---------------------------------------------------------------------------
# Pair scoring & thresholds
# ---------------------------------------------------------------------------
# Minimum fingerprint score required before running expensive LCS (DP)
PREFILTER = 0.10

# Linear combination weights for the final 0..100 similarity score
WEIGHT_HASH = 0.6
WEIGHT_LCS = 0.4

# Default percentage threshold to flag a pair and add a graph edge
THRESHOLD = 55

# Risk level lower bounds (checked from highest to lowest)
RISK_THRESHOLDS = {
    "High": 75,
    "Medium": 55,
    "Low": 35,
}

# Files with fewer than MIN_TOKENS cleaned tokens are labeled "Not enough data"
MIN_TOKENS = 30

# Minimum consecutive matched lines required to report a matching block
MIN_BLOCK_LINES = 2

# ---------------------------------------------------------------------------
# Normalization & upload safety
# ---------------------------------------------------------------------------
# Supported source/document extensions (also mirrored by engine.languages registry)
ALLOWED_EXTENSIONS = [
    ".py",
    ".ipynb",
    ".cpp",
    ".cc",
    ".cxx",
    ".hpp",
    ".c",
    ".h",
    ".java",
    ".js",
    ".txt",
    ".docx",
]

# Allowed k ranges in CLI and web UI validation
CODE_K_RANGE = (3, 15)
TEXT_K_RANGE = (3, 12)

# Prose / document profile defaults
TEXT_K = 5
TEXT_MIN_TOKENS = 60
TEXT_MIN_BLOCK_LINES = 2
IGNORE_REFERENCES = True
IGNORE_STOPWORDS = True

# Punctuation-independent prose scoring parameters (used only when kind == "prose")
PROSE_WINNOW_WINDOW = 4
PROSE_MAX_LCS_ITEMS = 600
PROSE_CONTAINMENT_CHUNK = 3
PROSE_WEIGHT_HASH = 0.40
PROSE_WEIGHT_LCS = 0.20
PROSE_WEIGHT_CONTAIN = 0.40

# Safety limits for .docx XML extraction (zip bombs & XML entity attacks)
DOCX_MAX_XML_BYTES = 10 * 1024 * 1024  # 10 MB uncompressed XML ceiling
DOCX_MAX_ZIP_ENTRIES = 500
DOCX_MAX_COMPRESSION_RATIO = 100

# Per-language-group detection profiles
LANGUAGE_PROFILES = {
    "python": {
        "label": "Python",
        "kind": "code",
        "k": K,
        "min_tokens": MIN_TOKENS,
        "min_block_lines": MIN_BLOCK_LINES,
        "ignore_imports": False,
    },
    "cpp": {
        "label": "C++",
        "kind": "code",
        "k": K,
        "min_tokens": MIN_TOKENS,
        "min_block_lines": MIN_BLOCK_LINES,
        "ignore_imports": False,
    },
    "c": {
        "label": "C",
        "kind": "code",
        "k": K,
        "min_tokens": MIN_TOKENS,
        "min_block_lines": MIN_BLOCK_LINES,
        "ignore_imports": False,
    },
    "java": {
        "label": "Java",
        "kind": "code",
        "k": K,
        "min_tokens": MIN_TOKENS,
        "min_block_lines": MIN_BLOCK_LINES,
        "ignore_imports": False,
    },
    "javascript": {
        "label": "JavaScript",
        "kind": "code",
        "k": K,
        "min_tokens": MIN_TOKENS,
        "min_block_lines": MIN_BLOCK_LINES,
        "ignore_imports": False,
    },
    "text": {
        "label": "Text / Document",
        "kind": "prose",
        "k": TEXT_K,
        "min_tokens": TEXT_MIN_TOKENS,
        "min_block_lines": TEXT_MIN_BLOCK_LINES,
        "ignore_imports": False,
        "ignore_references": IGNORE_REFERENCES,
        "ignore_stopwords": IGNORE_STOPWORDS,
    },
}

# Default toggle for dropping import lines during normalization
IGNORE_IMPORTS = False

# Upload safety limits
MAX_UPLOAD_FILES = 200
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB per file
MAX_TOTAL_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB safety ceiling for archives

# Directories and prefixes ignored during folder/ZIP loading
IGNORED_DIR_NAMES = {"__macosx", "__pycache__", ".git", ".svn", ".venv", "venv"}

# Utility and benchmark files inside sample_data that are not student submissions
IGNORED_FILENAMES = {"generate_samples.py", "expected.md"}


def get_risk_level(score: float) -> str:
    """Map a numeric similarity score (0..100) to a risk label.

    Why: Provides consistent risk labels across CLI, scoring engine, and web UI.
    Time complexity: O(1).
    """
    if score >= RISK_THRESHOLDS["High"]:
        return "High"
    if score >= RISK_THRESHOLDS["Medium"]:
        return "Medium"
    if score >= RISK_THRESHOLDS["Low"]:
        return "Low"
    return "None"
