"""Hand-written sentence splitter, English stopword list, and prose normalizer.

Used by .txt and .docx submissions so formatting differences (bold, headings,
capitalization, punctuation, common filler words, and optional References
sections) do not hide copied prose, while sentences act as display/LCS units.
"""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING, Optional

import config
from engine.normalizer import CleanedLine, CleanedToken, NormalizedFile, _stable_line_hash

if TYPE_CHECKING:
    from engine.file_loader import Submission


# Common abbreviations that end with a period but do NOT end a sentence
ABBREVIATIONS: frozenset[str] = frozenset(
    {
        "e.g",
        "i.e",
        "etc",
        "vs",
        "dr",
        "mr",
        "mrs",
        "ms",
        "prof",
        "fig",
        "figs",
        "eq",
        "eqs",
        "vol",
        "no",
        "pp",
        "p",
        "al",
        "st",
        "inc",
        "ltd",
        "u.s",
        "u.k",
        "a.m",
        "p.m",
        "jan",
        "feb",
        "mar",
        "apr",
        "jun",
        "jul",
        "aug",
        "sep",
        "oct",
        "nov",
        "dec",
    }
)

# Hand-written list of ~150 common English function/stop words
ENGLISH_STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
        "any", "are", "aren", "as", "at", "be", "because", "been", "before", "being",
        "below", "between", "both", "but", "by", "can", "cannot", "could", "did", "do",
        "does", "doing", "down", "during", "each", "either", "enough", "even", "ever",
        "every", "few", "for", "from", "further", "get", "gets", "got", "had", "has",
        "have", "having", "he", "her", "here", "hers", "herself", "him", "himself",
        "his", "how", "however", "i", "if", "in", "into", "is", "it", "its", "itself",
        "just", "keep", "less", "let", "like", "likely", "many", "may", "me", "might",
        "more", "most", "much", "must", "my", "myself", "neither", "no", "nor", "not",
        "now", "of", "off", "often", "on", "once", "only", "or", "other", "our", "ours",
        "ourselves", "out", "over", "own", "perhaps", "quite", "rather", "really",
        "same", "shall", "she", "should", "since", "so", "some", "someone", "something",
        "such", "than", "that", "the", "their", "theirs", "them", "themselves", "then",
        "there", "these", "they", "this", "those", "though", "through", "thus", "to",
        "too", "under", "until", "up", "upon", "us", "use", "used", "using", "very",
        "was", "we", "well", "were", "what", "whatever", "when", "where", "whether",
        "which", "while", "who", "whom", "whose", "why", "will", "with", "within",
        "without", "would", "yet", "you", "your", "yours", "yourself",
    }
)

_REF_HEADINGS: frozenset[str] = frozenset({"references", "bibliography", "works cited"})
_NUMBER_RE = re.compile(r"^\d+(?:\.\d+)?$")
_WORD_RE = re.compile(r"[a-z0-9]+(?:\.[a-z0-9]+)*")


def split_sentences(text: str) -> list[str]:
    """Split prose text into clean sentences on . ! ? and paragraph breaks.

    Rules:
      - Paragraph breaks (newlines) always start a new unit.
      - Periods inside decimals (e.g. 3.14) do not split.
      - Periods after common abbreviations (e.g., i.e., Dr., Mr., Mrs., vs., etc., Fig.)
        or single capital initials (J. K.) do not split.
      - Trailing closing quotes or brackets after . ! ? stay attached to the sentence.

    Why: Treats each sentence as one comparison/display unit for LCS and side-by-side diffs.
    Time complexity: O(N) where N is the character length of text.
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    sentences: list[str] = []

    for para in normalized.split("\n"):
        para = " ".join(para.split())
        if not para:
            continue

        start = 0
        i = 0
        n = len(para)
        while i < n:
            ch = para[i]
            if ch in (".", "!", "?"):
                # Decimal check: digit immediately before and after '.' (e.g. 3.14)
                if ch == "." and i > 0 and i + 1 < n and para[i - 1].isdigit() and para[i + 1].isdigit():
                    i += 1
                    continue

                # Abbreviation / multi-dot initialism check (e.g., i.e., Dr., Fig., J.)
                if ch == ".":
                    j = i - 1
                    while j >= start and (para[j].isalnum() or para[j] == "."):
                        j -= 1
                    token_before = para[j + 1 : i].lower()
                    # Check abbreviations or internal dots like 'e.g' followed by '.'
                    if token_before in ABBREVIATIONS or (len(token_before) == 1 and token_before.isalpha()):
                        i += 1
                        continue
                    # Also do not split right in the middle of 'e.g.' / 'i.e.' when next char is a letter
                    if i + 1 < n and para[i + 1].isalpha():
                        i += 1
                        continue

                # Consume repeated punctuation (.!?) and closing quotes/brackets
                end = i + 1
                while end < n and para[end] in ".!?\"')]}":
                    end += 1

                # Split only if followed by whitespace or end of paragraph
                if end == n or para[end].isspace():
                    piece = para[start:end].strip()
                    if piece:
                        sentences.append(piece)
                    while end < n and para[end].isspace():
                        end += 1
                    start = end
                    i = end
                    continue
            i += 1

        tail = para[start:].strip()
        if tail:
            sentences.append(tail)

    return sentences


def normalize_prose(
    submission: Submission,
    ignore_references: Optional[bool] = None,
    ignore_stopwords: Optional[bool] = None,
) -> NormalizedFile:
    """Normalize a prose submission (.txt or .docx) into word tokens & sentence lines.

    Steps:
      1. Optionally drop everything from a References/Bibliography/Works Cited heading onward.
      2. Unicode NFKC normalize and lowercase each sentence.
      3. Replace numeric tokens with NUM and strip punctuation.
      4. Optionally remove common English stopwords (~150 words).
      5. Keep 1-based sentence index on every CleanedToken and build CleanedLine hashes.

    Why: Lets Rabin-Karp word k-grams and sentence LCS detect copied text despite
    formatting, capitalization, punctuation, or minor filler-word changes.
    Time complexity: O(N) where N is character length of submission.raw_text.
    """
    drop_refs = config.IGNORE_REFERENCES if ignore_references is None else ignore_references
    drop_stops = config.IGNORE_STOPWORDS if ignore_stopwords is None else ignore_stopwords

    sentences = submission.lines if submission.lines else split_sentences(submission.raw_text)

    tokens: list[CleanedToken] = []
    cleaned_lines: list[CleanedLine] = []

    for sent_idx, raw_sent in enumerate(sentences, start=1):
        heading_check = unicodedata.normalize("NFKC", raw_sent).strip().rstrip(":").lower()
        if drop_refs and heading_check in _REF_HEADINGS:
            # Drop the heading and everything after it
            break

        norm_sent = unicodedata.normalize("NFKC", raw_sent).lower()
        raw_words = _WORD_RE.findall(norm_sent)

        kept_words: list[str] = []
        for word in raw_words:
            if _NUMBER_RE.match(word):
                kept_words.append("NUM")
            elif drop_stops and word in ENGLISH_STOPWORDS:
                continue
            else:
                kept_words.append(word)

        if not kept_words:
            continue

        for w in kept_words:
            tokens.append(CleanedToken(text=w, line=sent_idx))

        line_text = " ".join(kept_words)
        cleaned_lines.append(
            CleanedLine(
                orig_line=sent_idx,
                text=line_text,
                line_hash=_stable_line_hash(line_text),
            )
        )

    return NormalizedFile(
        file_id=submission.id,
        filename=submission.filename,
        tokens=tokens,
        token_ints=[],
        cleaned_lines=cleaned_lines,
        mode="prose",
    )
