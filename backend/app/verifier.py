import re

from app.schemas import AnalysisItem


def _build_whitespace_flexible_pattern(quote: str) -> re.Pattern[str]:
    """Build a regex where any whitespace sequence in the quote matches any whitespace run."""
    # Split on whitespace runs so words/punctuation stay escaped and spaces stay flexible
    parts = re.split(r"\s+", quote.strip())
    escaped_parts = [re.escape(part) for part in parts if part]
    if not escaped_parts:
        return re.compile(r"(?!)")  # Never matches empty/whitespace-only quotes
    flex_body = r"\s+".join(escaped_parts)
    return re.compile(flex_body)


def find_quote_occurrences(original_text: str, quote: str) -> list[tuple[int, int, str]]:
    """Return all (start, end, matched_original_quote) tuples for quote in original_text."""
    if not quote or not quote.strip():
        return []
    pattern = _build_whitespace_flexible_pattern(quote)
    return [(m.start(), m.end(), m.group(0)) for m in pattern.finditer(original_text)]


def verify_items(original_text: str, items: list[AnalysisItem]) -> list[AnalysisItem]:
    """Verify quote-bearing items against original_text and attach exact offsets."""
    verified: list[AnalysisItem] = []

    for item in items:
        # Checklist or non-quote items with quote=None do not claim a text span
        if item.quote is None:
            verified.append(item.model_copy(update={"start": None, "end": None}))
            continue

        matches = find_quote_occurrences(original_text, item.quote)
        if not matches:
            # Rule: if a quote is not in the original text, drop it completely
            continue

        chosen_start, chosen_end, matched_quote = matches[0]

        # If a hint offset was provided, pick the occurrence closest to it
        if item.start is not None:
            hint = item.start
            chosen_start, chosen_end, matched_quote = min(
                matches, key=lambda span: abs(span[0] - hint)
            )

        verified.append(
            item.model_copy(
                update={
                    "quote": matched_quote,
                    "start": chosen_start,
                    "end": chosen_end,
                }
            )
        )

    return verified