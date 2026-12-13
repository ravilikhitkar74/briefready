from app.rules import (
    find_confirmed_items,
    find_missing_checklist_items,
    find_vague_words,
    run_rules_engine,
)

SAMPLE_REQUEST = (
    "We need a modern brand redesign and marketing site ready for launch on October 14th. "
    "It should look clean, work smoothly on mobile, and let us update blog posts quickly without a dev."
)


def test_sample_confirmed_date_and_deliverable() -> None:
    confirmed = find_confirmed_items(SAMPLE_REQUEST)
    quotes = [item.quote for item in confirmed]
    assert "October 14th" in quotes
    assert "marketing site" in quotes

    for item in confirmed:
        assert item.quote is not None
        assert item.start is not None and item.end is not None
        assert SAMPLE_REQUEST[item.start : item.end] == item.quote


def test_sample_unclear_vague_words_and_offsets() -> None:
    unclear = find_vague_words(SAMPLE_REQUEST)
    quotes = [item.quote for item in unclear]
    assert quotes == ["modern", "clean", "smoothly", "quickly"]

    for item in unclear:
        assert item.label == "unclear"
        assert item.quote is not None
        assert item.start is not None and item.end is not None
        assert SAMPLE_REQUEST[item.start : item.end] == item.quote


def test_vague_words_match_whole_words_only() -> None:
    # "modernize" or "cleanup" should NOT trigger "modern" or "clean"
    text = "We want to modernize the codebase and do a database cleanup."
    assert find_vague_words(text) == []


def test_missing_checklist_items() -> None:
    missing = find_missing_checklist_items(SAMPLE_REQUEST)
    missing_categories = {item.category for item in missing}
    assert "brand_assets" in missing_categories
    assert "content_owner" in missing_categories
    assert "definition_of_done" in missing_categories
    for item in missing:
        assert item.quote is None
        assert item.start is None
        assert item.end is None


def test_missing_scope_when_no_pages_or_features_given() -> None:
    vague_text = "We want something nice and modern for our company."
    missing = find_missing_checklist_items(vague_text)
    missing_categories = {item.category for item in missing}
    assert "scope" in missing_categories
    assert "deadline" in missing_categories


def test_run_rules_engine_combines_all_detectors() -> None:
    items = run_rules_engine(SAMPLE_REQUEST)
    labels = {item.label for item in items}
    assert labels == {"confirmed", "unclear", "missing"}