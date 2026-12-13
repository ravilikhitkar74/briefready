import re

from app.schemas import AnalysisItem, ContradictionItem
from app.vague_words import VAGUE_WORDS

# Matches month-name dates (e.g., "October 14th", "Oct 14", "14 October 2026")
# or numeric dates (e.g., "14/10/2026", "2026-10-14", "10-14-26")
DATE_PATTERN = re.compile(
    r"\b(?:"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
    r"|\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"(?:,?\s+\d{4})?"
    r"|\d{1,4}[/-]\d{1,2}[/-]\d{2,4}"
    r")\b",
    re.IGNORECASE,
)

# Clear deliverable nouns that indicate what is being built
DELIVERABLE_PATTERN = re.compile(
    r"\b(?:website|web\s*site|landing\s*page|mobile\s*app|app|application|"
    r"logo|brand\s*identity|brand\s*guidelines|style\s*guide|brochure|"
    r"marketing\s*site|e-?commerce\s*store|dashboard|prototype|mvp)\b",
    re.IGNORECASE,
)

# Contradiction / scope-risk patterns
URGENT_TIMELINE_PATTERN = re.compile(
    r"\b(?:asap|urgent|urgently|tomorrow|this\s+week|next\s+few\s+days|immediately|rush)\b",
    re.IGNORECASE,
)
LARGE_SCOPE_PATTERN = re.compile(
    r"\b(?:full\s+redesign|brand\s+redesign|e-?commerce\s*store|mobile\s*app|"
    r"custom\s+cms|dashboard|admin\s+panel|multiple\s+pages|enterprise)\b",
    re.IGNORECASE,
)
TIGHT_BUDGET_PATTERN = re.compile(
    r"\b(?:low\s+budget|tight\s+budget|minimal\s+budget|cheap|inexpensive|limited\s+budget|free)\b",
    re.IGNORECASE,
)
PREMIUM_SCOPE_PATTERN = re.compile(
    r"\b(?:premium|custom|enterprise|scalable|e-?commerce\s*store|mobile\s*app|bespoke)\b",
    re.IGNORECASE,
)
MINIMAL_STYLE_PATTERN = re.compile(
    r"\b(?:minimal|simple|basic|barebones)\b",
    re.IGNORECASE,
)
COMPLEX_FEATURE_PATTERN = re.compile(
    r"\b(?:animations?|interactive|e-?commerce\s*store|dashboard|admin\s+panel|complex|multi-?role)\b",
    re.IGNORECASE,
)

# Checklist detectors: if a pattern matches, the item is NOT missing
CHECKLIST_PATTERNS: dict[str, tuple[str, re.Pattern[str], str]] = {
    "scope": (
        "scope",
        re.compile(
            r"\b(?:pages?|screens?|views?|features?|sections?|tabs?|blog|cms|"
            r"login|auth|checkout|payments?|dashboard|admin|form|forms|redesign|rebuild)\b",
            re.IGNORECASE,
        ),
        "No concrete pages, screens, or features are listed in the request.",
    ),
    "deadline": (
        "deadline",
        re.compile(
            r"\b(?:deadline|launch|due|by|before|target\s*date|launch\s*date|"
            r"week|weeks|month|months|quarter|q[1-4]|today|tomorrow|monday|tuesday|"
            r"wednesday|thursday|friday|saturday|sunday)\b|"
            + DATE_PATTERN.pattern,
            re.IGNORECASE,
        ),
        "No target launch date, milestone, or delivery timeframe is mentioned.",
    ),
    "content_owner": (
        "content_owner",
        re.compile(
            r"\b(?:copy|content|text|images?|photos?|videos?|assets?)\s+(?:from|by|provided\s+by|supplied\s+by)|"
            r"\b(?:we\s+will\s+provide|client\s+provides|team\s+will\s+(?:supply|provide)|content\s+owner|"
            r"copywriter|our\s+team\s+writes|we\s+have\s+the\s+text|we\s+have\s+the\s+copy)\b",
            re.IGNORECASE,
        ),
        "It is unclear who provides or owns the final text, copy, images, or media.",
    ),
    "brand_assets": (
        "brand_assets",
        re.compile(
            r"\b(?:brand\s*kit|brand\s*guide|brand\s*guidelines|style\s*guide|"
            r"logo|logos|colours?|colors?|palette|typography|fonts?|"
            r"figma|design\s*system|brand\s*assets?)\b",
            re.IGNORECASE,
        ),
        "No existing logo, color palette, typography, or brand guidelines are mentioned.",
    ),
    "definition_of_done": (
        "definition_of_done",
        re.compile(
            r"\b(?:acceptance\s*criteria|definition\s*of\s*done|done\s+when|"
            r"sign-?off|approval|launch\s*checklist|requirements?|metrics?|kpi|kpis|"
            r"lighthouse|seo|responsive|accessibility)\b",
            re.IGNORECASE,
        ),
        "No clear completion criteria, sign-off conditions, or acceptance checks are defined.",
    ),
}


def find_vague_words(text: str) -> list[AnalysisItem]:
    """Find vague words in text as whole words (case-insensitive) with exact offsets."""
    items: list[AnalysisItem] = []
    for word, spec in VAGUE_WORDS.items():
        pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
        for match in pattern.finditer(text):
            items.append(
                AnalysisItem(
                    label="unclear",
                    category=spec.category,
                    quote=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    reason=spec.reason,
                    rule="vague_word_detector",
                )
            )
    items.sort(key=lambda item: (item.start if item.start is not None else -1))
    return items


def find_confirmed_items(text: str) -> list[AnalysisItem]:
    """Detect concrete dates, deliverables, and resolved checklist facts as confirmed."""
    items: list[AnalysisItem] = []

    for match in DATE_PATTERN.finditer(text):
        items.append(
            AnalysisItem(
                label="confirmed",
                category="deadline",
                quote=match.group(0),
                start=match.start(),
                end=match.end(),
                reason="Concrete date mentioned in the client request.",
                rule="concrete_date_detector",
            )
        )

    for match in DELIVERABLE_PATTERN.finditer(text):
        items.append(
            AnalysisItem(
                label="confirmed",
                category="deliverable",
                quote=match.group(0),
                start=match.start(),
                end=match.end(),
                reason="Explicit deliverable type mentioned in the client request.",
                rule="deliverable_noun_detector",
            )
        )

    confirmed_checklist_meta = {
        "brand_assets": ("Brand or design asset mentioned in the text.", "brand_assets_detector"),
        "content_owner": ("Content ownership or supply responsibility mentioned.", "content_owner_detector"),
        "definition_of_done": ("Completion or sign-off criterion mentioned.", "definition_of_done_detector"),
    }
    for category, (reason, rule_name) in confirmed_checklist_meta.items():
        _, pattern, _ = CHECKLIST_PATTERNS[category]
        for match in pattern.finditer(text):
            items.append(
                AnalysisItem(
                    label="confirmed",
                    category=category,
                    quote=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    reason=reason,
                    rule=rule_name,
                )
            )

    items.sort(key=lambda item: (item.start if item.start is not None else -1))
    return items


def find_missing_checklist_items(text: str) -> list[AnalysisItem]:
    """Check the five decision areas and emit a 'missing' item if no signal appears."""
    missing_items: list[AnalysisItem] = []
    for category, (_, pattern, reason) in CHECKLIST_PATTERNS.items():
        if not pattern.search(text):
            missing_items.append(
                AnalysisItem(
                    label="missing",
                    category=category,
                    quote=None,
                    start=None,
                    end=None,
                    reason=reason,
                    rule="missing_checklist_detector",
                )
            )
    return missing_items


def find_contradictions(text: str) -> list[ContradictionItem]:
    """Detect deterministic contradictions and scope-risk tensions in the request."""
    contradictions: list[ContradictionItem] = []

    # 1. Multiple distinct concrete dates
    date_matches = list(DATE_PATTERN.finditer(text))
    unique_dates: list[str] = []
    for m in date_matches:
        val = m.group(0)
        if val.lower() not in {d.lower() for d in unique_dates}:
            unique_dates.append(val)
    if len(unique_dates) >= 2:
        contradictions.append(
            ContradictionItem(
                type="deadline_conflict",
                quote_a=unique_dates[0],
                quote_b=unique_dates[1],
                explanation=(
                    f"Multiple dates ('{unique_dates[0]}' and '{unique_dates[1]}') appear in the request. "
                    "Clarify which is the final launch deadline vs. an interim milestone."
                ),
                severity="high",
            )
        )

    # 2. Urgent timeline vs. large scope
    urgent_match = URGENT_TIMELINE_PATTERN.search(text)
    large_scope_match = LARGE_SCOPE_PATTERN.search(text)
    if urgent_match and large_scope_match:
        contradictions.append(
            ContradictionItem(
                type="scope_vs_timeline",
                quote_a=urgent_match.group(0),
                quote_b=large_scope_match.group(0),
                explanation=(
                    f"Urgent timeline ('{urgent_match.group(0)}') conflicts with large scope "
                    f"('{large_scope_match.group(0)}'). Confirm MVP cutlines or a realistic schedule."
                ),
                severity="high",
            )
        )

    # 3. Tight budget vs. premium/complex scope
    budget_match = TIGHT_BUDGET_PATTERN.search(text)
    premium_match = PREMIUM_SCOPE_PATTERN.search(text)
    if budget_match and premium_match:
        contradictions.append(
            ContradictionItem(
                type="budget_vs_scope",
                quote_a=budget_match.group(0),
                quote_b=premium_match.group(0),
                explanation=(
                    f"Constrained budget ('{budget_match.group(0)}') may not align with "
                    f"'{premium_match.group(0)}' expectations. Align on budget range and priorities."
                ),
                severity="high",
            )
        )

    # 4. Minimal/simple style vs. complex interactive features
    minimal_match = MINIMAL_STYLE_PATTERN.search(text)
    complex_match = COMPLEX_FEATURE_PATTERN.search(text)
    if minimal_match and complex_match:
        contradictions.append(
            ContradictionItem(
                type="scope_design_tension",
                quote_a=minimal_match.group(0),
                quote_b=complex_match.group(0),
                explanation=(
                    f"Request asks for '{minimal_match.group(0)}' alongside '{complex_match.group(0)}'. "
                    "Clarify which features are essential vs. nice-to-have."
                ),
                severity="medium",
            )
        )

    return contradictions


def run_rules_engine(text: str) -> list[AnalysisItem]:
    """Run all deterministic rule detectors on the input text."""
    return (
        find_confirmed_items(text)
        + find_vague_words(text)
        + find_missing_checklist_items(text)
    )