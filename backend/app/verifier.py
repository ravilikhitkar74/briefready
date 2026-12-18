from __future__ import annotations

import re
from typing import Literal
import unicodedata

from app.schemas import AnalysisItem, SourceUnit

MatchType = Literal["exact", "normalized"]

_INVISIBLE_CHARS = frozenset({"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad"})

_TYPOGRAPHIC_MAP = str.maketrans(
    {
        "\u2018": "'",   # ‘
        "\u2019": "'",   # ’
        "\u201a": "'",   # ‚
        "\u201b": "'",   # ‛
        "\u2032": "'",   # ′
        "\u201c": '"',   # “
        "\u201d": '"',   # ”
        "\u201e": '"',   # „
        "\u201f": '"',   # ‟
        "\u2033": '"',   # ″
        "\u2010": "-",   # ‐
        "\u2011": "-",   # ‑
        "\u2012": "-",   # ‒
        "\u2013": "-",   # –
        "\u2014": "-",   # —
        "\u2015": "-",   # ―
        "\u2212": "-",   # −
        "\u2026": "...", # …
        "\u00a0": " ",   # NBSP
        "\u2007": " ",   # figure space
        "\u2009": " ",   # thin space
        "\u202f": " ",   # narrow NBSP
    }
)


def _build_whitespace_flexible_pattern(quote: str) -> re.Pattern[str]:
    """Build a regex where any whitespace sequence in the quote matches any whitespace run."""
    parts = re.split(r"\s+", quote.strip())
    escaped_parts = [re.escape(part) for part in parts if part]
    if not escaped_parts:
        return re.compile(r"(?!)")  # Never matches empty/whitespace-only quotes
    flex_body = r"\s+".join(escaped_parts)
    return re.compile(flex_body)


def _normalize_with_map(text: str) -> tuple[str, list[int], list[int]]:
    """Normalize Unicode/punctuation while mapping each output char back to raw [start:end] offsets."""
    out_chars: list[str] = []
    start_map: list[int] = []
    end_map: list[int] = []

    n = len(text)
    i = 0
    prev_was_space = False

    while i < n:
        cluster_start = i
        ch = text[i]
        i += 1
        # Keep combining marks (e.g., Devanagari nukta \u093c) grouped with their base character
        while i < n and unicodedata.combining(text[i]) != 0:
            i += 1
        cluster_end = i

        raw_cluster = text[cluster_start:cluster_end]
        # Remove invisible zero-width joiners / BOMs without breaking offset mapping
        cleaned = "".join(c for c in raw_cluster if c not in _INVISIBLE_CHARS)
        if not cleaned:
            continue

        canon = unicodedata.normalize("NFC", cleaned).translate(_TYPOGRAPHIC_MAP)

        for c in canon:
            if c.isspace():
                if not out_chars:
                    continue  # Trim leading normalized whitespace
                if prev_was_space:
                    end_map[-1] = cluster_end
                else:
                    out_chars.append(" ")
                    start_map.append(cluster_start)
                    end_map.append(cluster_end)
                    prev_was_space = True
            else:
                out_chars.append(c)
                start_map.append(cluster_start)
                end_map.append(cluster_end)
                prev_was_space = False

    # Trim trailing normalized whitespace
    while out_chars and out_chars[-1] == " ":
        out_chars.pop()
        start_map.pop()
        end_map.pop()

    return "".join(out_chars), start_map, end_map


def find_quote_occurrences_with_mode(
    original_text: str, quote: str
) -> list[tuple[int, int, str, MatchType]]:
    """Return (start, end, matched_original_quote, match_type) tuples for quote in original_text."""
    if not original_text or not quote or not quote.strip():
        return []

    # 1. Exact pass (whitespace-flexible verbatim match)
    pattern = _build_whitespace_flexible_pattern(quote)
    exact_matches = [
        (m.start(), m.end(), m.group(0), "exact")
        for m in pattern.finditer(original_text)
    ]
    if exact_matches:
        return exact_matches

    # 2. Normalized pass (Unicode NFC + invisible chars + smart punctuation + collapsed spaces)
    norm_quote, _, _ = _normalize_with_map(quote)
    if not norm_quote:
        return []

    norm_orig, start_map, end_map = _normalize_with_map(original_text)
    if not norm_orig:
        return []

    normalized_matches: list[tuple[int, int, str, MatchType]] = []
    q_len = len(norm_quote)
    search_from = 0

    while True:
        idx = norm_orig.find(norm_quote, search_from)
        if idx == -1:
            break
        raw_start = start_map[idx]
        raw_end = end_map[idx + q_len - 1]
        normalized_matches.append(
            (raw_start, raw_end, original_text[raw_start:raw_end], "normalized")
        )
        search_from = idx + max(1, q_len)

    return normalized_matches


def find_quote_occurrences(original_text: str, quote: str) -> list[tuple[int, int, str]]:
    """Return all (start, end, matched_original_quote) tuples for quote in original_text."""
    return [
        (start, end, matched)
        for start, end, matched, _ in find_quote_occurrences_with_mode(original_text, quote)
    ]


def verify_items(
    original_text: str,
    items: list[AnalysisItem],
    source_units: list[SourceUnit] | None = None,
) -> list[AnalysisItem]:
    """Verify quote-bearing items against original_text and attach exact offsets and match_type."""
    from app.ingestion import find_source_unit

    verified: list[AnalysisItem] = []

    for item in items:
        # Checklist or non-quote items with quote=None do not claim a text span
        if item.quote is None:
            verified.append(item.model_copy(update={"start": None, "end": None}))
            continue

        matches = find_quote_occurrences_with_mode(original_text, item.quote)
        if not matches:
            # Rule: if a quote is not in the original text, drop it completely
            continue

        chosen_start, chosen_end, matched_quote, match_type = matches[0]

        # If a hint offset was provided, pick the occurrence closest to it
        if item.start is not None:
            hint = item.start
            chosen_start, chosen_end, matched_quote, match_type = min(
                matches, key=lambda span: abs(span[0] - hint)
            )

        updates: dict = {
            "quote": matched_quote,
            "start": chosen_start,
            "end": chosen_end,
            "match_type": match_type,
        }

        if source_units:
            unit = find_source_unit(source_units, chosen_start, chosen_end)
            if unit is not None:
                updates["source_unit_id"] = unit.id
                updates["source_label"] = unit.label

        verified.append(item.model_copy(update=updates))

    return verified