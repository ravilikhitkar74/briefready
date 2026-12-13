from app.schemas import AnalysisItem
from app.verifier import find_quote_occurrences, verify_items


def test_exact_match_and_offsets() -> None:
    text = "Target launch date is October 14th for our new site."
    item = AnalysisItem(
        label="confirmed",
        category="deadline",
        quote="October 14th",
        reason="Launch date mentioned.",
    )

    result = verify_items(text, [item])
    assert len(result) == 1
    assert result[0].quote == "October 14th"
    assert result[0].start is not None and result[0].end is not None
    assert text[result[0].start : result[0].end] == "October 14th"


def test_whitespace_run_equivalence() -> None:
    text = "We need a   modern\n\tbrand   redesign now."
    item = AnalysisItem(
        label="unclear",
        category="brand_assets",
        quote="modern brand redesign",
        reason="Style is subjective.",
    )

    result = verify_items(text, [item])
    assert len(result) == 1
    assert result[0].quote == "modern\n\tbrand   redesign"
    assert result[0].start is not None and result[0].end is not None
    assert text[result[0].start : result[0].end] == result[0].quote


def test_drops_invented_quote_not_in_original_text() -> None:
    text = "We want a clean landing page."
    invented = AnalysisItem(
        label="confirmed",
        category="scope",
        quote="iOS and Android native apps",
        reason="Invented by model.",
    )
    valid = AnalysisItem(
        label="unclear",
        category="brand_assets",
        quote="clean",
        reason="Aesthetic is vague.",
    )

    result = verify_items(text, [invented, valid])
    assert len(result) == 1
    assert result[0].quote == "clean"


def test_quote_appearing_twice_uses_hint_or_first_occurrence() -> None:
    text = "Phase 1 due Friday. Phase 2 due Friday."
    occurrences = find_quote_occurrences(text, "Friday")
    assert len(occurrences) == 2
    assert occurrences[0][:2] == (12, 18)
    assert occurrences[1][:2] == (32, 38)

    # Without a start hint, picks the first occurrence
    first_only = verify_items(
        text,
        [AnalysisItem(label="confirmed", category="deadline", quote="Friday", reason="Date")],
    )
    assert first_only[0].start == 12
    assert first_only[0].end == 18

    # With a start hint near the second occurrence, picks the second one
    second_via_hint = verify_items(
        text,
        [
            AnalysisItem(
                label="confirmed",
                category="deadline",
                quote="Friday",
                start=30,
                reason="Date",
            )
        ],
    )
    assert second_via_hint[0].start == 32
    assert second_via_hint[0].end == 38