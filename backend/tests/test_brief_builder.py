from app.brief_builder import build_brief, build_questions
from app.schemas import AnalysisItem


def test_brief_uses_only_confirmed_items() -> None:
    items = [
        AnalysisItem(
            label="confirmed",
            category="deliverable",
            quote="marketing site",
            start=34,
            end=48,
            reason="Explicit deliverable.",
        ),
        AnalysisItem(
            label="confirmed",
            category="deadline",
            quote="October 14th",
            start=69,
            end=81,
            reason="Concrete date.",
        ),
        # Unclear and missing items MUST NOT leak into brief sections
        AnalysisItem(
            label="unclear",
            category="scope",
            quote="quickly",
            start=130,
            end=137,
            reason="Unmeasured.",
        ),
        AnalysisItem(
            label="missing",
            category="brand_assets",
            quote=None,
            start=None,
            end=None,
            reason="No brand assets.",
        ),
    ]

    brief = build_brief(items)
    sections_by_title = {s.title: s for s in brief.sections}

    assert sections_by_title["Deliverable"].status == "confirmed"
    assert sections_by_title["Deliverable"].content == "marketing site"
    assert sections_by_title["Deadline"].status == "confirmed"
    assert sections_by_title["Deadline"].content == "October 14th"

    for unconfirmed_title in [
        "Scope (pages/features)",
        "Brand/design assets",
        "Content owner",
        "Definition of done",
        "Constraints",
    ]:
        assert sections_by_title[unconfirmed_title].status == "to_be_confirmed"
        assert sections_by_title[unconfirmed_title].content == "To be confirmed"


def test_questions_priority_ordering_and_cap() -> None:
    items = [
        AnalysisItem(label="missing", category="constraints", reason="No budget noted."),
        AnalysisItem(label="missing", category="content_owner", reason="No copy owner."),
        AnalysisItem(label="missing", category="deadline", reason="No date."),
        AnalysisItem(label="missing", category="scope", reason="No pages."),
        AnalysisItem(label="missing", category="brand_assets", reason="No logo."),
        AnalysisItem(label="unclear", category="brand_assets", quote="modern", reason="Vague."),
        AnalysisItem(label="unclear", category="brand_assets", quote="clean", reason="Vague."),
        AnalysisItem(label="unclear", category="definition_of_done", quote="smoothly", reason="Vague."),
        AnalysisItem(label="unclear", category="scope", quote="quickly", reason="Vague."),
        AnalysisItem(label="unclear", category="scope", quote="simple", reason="Vague."),
        AnalysisItem(label="unclear", category="brand_assets", quote="nice", reason="Vague."),
        AnalysisItem(label="unclear", category="definition_of_done", quote="fast", reason="Vague."),
    ]

    questions = build_questions(items)
    assert len(questions) == 10

    ranks = {"high": 0, "medium": 1, "low": 2}
    numeric_priorities = [ranks[q.priority] for q in questions]
    assert numeric_priorities == sorted(numeric_priorities)
    assert questions[0].priority == "high"