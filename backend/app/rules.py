from __future__ import annotations

import re
import unicodedata

from app.ingestion import attach_provenance, check_chronological_update
from app.schemas import AnalysisItem, ContradictionItem, SourceUnit
from app.vague_words import ALL_VAGUE_WORDS
from app.verifier import _normalize_with_map

# Unicode word chars covering ASCII/Latin + Devanagari letters, matras, and digits
# (intentionally excludes Devanagari danda \u0964 and double danda \u0965).
_WORD_CHAR = r"A-Za-z0-9_\u0900-\u0963\u0966-\u097F"


def _wrap_boundary(inner: str) -> str:
    """Wrap a pattern with word boundaries that work for both Latin and Devanagari."""
    return rf"(?<![{_WORD_CHAR}])(?:{inner})(?![{_WORD_CHAR}])"


_EN_MONTH = (
    r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
)
_HI_MONTH = (
    r"(?:जनवरी|फ़रवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|"
    r"सितंबर|सितम्बर|अक्टूबर|नवंबर|नवम्बर|दिसंबर|दिसम्बर)"
)

# Matches English month-name dates, Hindi month-name dates, or numeric dates
DATE_PATTERN = re.compile(
    _wrap_boundary(
        rf"{_EN_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?"
        rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+{_EN_MONTH}(?:,?\s+\d{{4}})?"
        rf"|{_HI_MONTH}\s+\d{{1,2}}(?:,?\s+\d{{4}})?"
        rf"|\d{{1,2}}\s+{_HI_MONTH}(?:,?\s+\d{{4}})?"
        r"|\d{1,4}[/-]\d{1,2}[/-]\d{2,4}"
    ),
    re.IGNORECASE,
)

# Clear deliverable nouns (English + Hindi/Hinglish)
DELIVERABLE_PATTERN = re.compile(
    _wrap_boundary(
        r"website|web\s*site|landing\s*page|mobile\s*app|app|application|"
        r"logo|brand\s*identity|brand\s*guidelines|style\s*guide|brochure|"
        r"marketing\s*site|e-?commerce\s*store|dashboard|prototype|mvp|portfolio|"
        r"वेबसाइट|लैंडिंग\s*पेज|मोबाइल\s*ऐप|ऐप|लोगो|डैशबोर्ड|ई-?कॉमर्स(?:\s*स्टोर)?|"
        r"ब्रोशर|प्रोटोटाइप|पोर्टफोलियो"
    ),
    re.IGNORECASE,
)

# Contradiction / scope-risk patterns (English + Hindi/Hinglish)
URGENT_TIMELINE_PATTERN = re.compile(
    _wrap_boundary(
        r"asap|urgent|urgently|tomorrow|this\s+week|next\s+few\s+days|immediately|rush|"
        r"jaldi|jald\s+se\s+jald|fatafat|turant|kal\s+tak|aaj\s+hi|abhi|"
        r"जल्दी|जल्द\s+से\s+जल्द|फटाफट|तुरंत|कल\s+तक|आज\s+ही"
    ),
    re.IGNORECASE,
)
LARGE_SCOPE_PATTERN = re.compile(
    _wrap_boundary(
        r"full\s+redesign|brand\s+redesign|e-?commerce\s*store|mobile\s*app|"
        r"custom\s+cms|dashboard|admin\s+panel|multiple\s+pages|enterprise|custom\s+app|"
        r"पूरी\s+रीडिज़ाइन|पूरा\s+रीडिजाइन|ई-?कॉमर्स|मोबाइल\s+ऐप|डैशबोर्ड|"
        r"एडमिन\s+पैनल|बहुत\s+सारे\s+पेज"
    ),
    re.IGNORECASE,
)
TIGHT_BUDGET_PATTERN = re.compile(
    _wrap_boundary(
        r"low\s+budget|tight\s+budget|minimal\s+budget|cheap|inexpensive|"
        r"limited\s+budget|free|kam\s+budget|sasta|free\s+mein|bina\s+paise|"
        r"low\s+cost|कम\s+बजट|सस्ता|फ्री\s+में|कम\s+खर्च|कम\s+पैसे"
    ),
    re.IGNORECASE,
)
PREMIUM_SCOPE_PATTERN = re.compile(
    _wrap_boundary(
        r"premium|custom|enterprise|scalable|e-?commerce\s*store|mobile\s*app|bespoke|"
        r"high[- ]end|प्रीमियम|कस्टम|एंटरप्राइज|स्केलेबल|ई-?कॉमर्स|मोबाइल\s+ऐप"
    ),
    re.IGNORECASE,
)
MINIMAL_STYLE_PATTERN = re.compile(
    _wrap_boundary(
        r"minimal|simple|basic|barebones|simple\s+sa|basic\s+sa|"
        r"सिंपल|साधारण|बेसिक|मिनिमल"
    ),
    re.IGNORECASE,
)
COMPLEX_FEATURE_PATTERN = re.compile(
    _wrap_boundary(
        r"animations?|interactive|e-?commerce\s*store|dashboard|admin\s+panel|"
        r"complex|multi-?role|multi-?vendor|marketplace|payment\s+gateway|"
        r"live\s+tracking|chat\s+system|ai\s+chatbot|"
        r"एनिमेशन|डैशबोर्ड|एडमिन\s+पैनल|पेमेंट\s+गेटवे"
    ),
    re.IGNORECASE,
)

# Numeric page/screen count conflict pattern (e.g., "5 pages" vs "12 pages" / "5 पेज")
PAGE_COUNT_PATTERN = re.compile(
    rf"(?<![{_WORD_CHAR}])(\d{{1,3}})[\s-]+(?:pages?|screens?|पेज|स्क्रीन)(?![{_WORD_CHAR}])",
    re.IGNORECASE,
)

# Explicit currency budget conflict pattern (requires currency marker to avoid matching dates/phones)
BUDGET_AMOUNT_PATTERN = re.compile(
    rf"(₹|rs\.?|inr|\$|usd)\s*(\d[\d,]*(?:\.\d+)?)\s*"
    rf"(k|lakh|lakhs|lac|lacs|crore|लाख|हजार|हज़ार)?(?![{_WORD_CHAR}])",
    re.IGNORECASE,
)

# Checklist detectors: if a pattern matches, the item is NOT missing
CHECKLIST_PATTERNS: dict[str, tuple[str, re.Pattern[str], str]] = {
    "scope": (
        "scope",
        re.compile(
            _wrap_boundary(
                r"pages?|screens?|views?|features?|sections?|tabs?|blog|cms|"
                r"login|auth|checkout|payments?|dashboard|admin|form|forms|redesign|rebuild|"
                r"पेज|पेजों|पृष्ठ|स्क्रीन|फीचर|फीचर्स|लॉगिन|चेकआउट|पेमेंट|डैशबोर्ड|"
                r"एडमिन|फॉर्म|रीडिज़ाइन|रीडिजाइन"
            ),
            re.IGNORECASE,
        ),
        "No concrete pages, screens, or features are listed in the request.",
    ),
    "deadline": (
        "deadline",
        re.compile(
            _wrap_boundary(
                r"deadline|launch|due|by|before|target\s*date|launch\s*date|"
                r"week|weeks|month|months|quarter|q[1-4]|today|tomorrow|monday|tuesday|"
                r"wednesday|thursday|friday|saturday|sunday|"
                r"mahina|mahine|hafta|hafte|tarikh|somwar|mangalwar|budhwar|"
                r"guruwar|shukrawar|shaniwar|raviwar|"
                r"डेडलाइन|लॉन्च|तारीख|हफ्ता|हफ्ते|महीना|महीने|"
                r"सोमवार|मंगलवार|बुधवार|गुरुवार|शुक्रवार|शनिवार|रविवार"
            )
            + "|"
            + DATE_PATTERN.pattern,
            re.IGNORECASE,
        ),
        "No target launch date, milestone, or delivery timeframe is mentioned.",
    ),
    "content_owner": (
        "content_owner",
        re.compile(
            _wrap_boundary(
                r"(?:copy|content|text|images?|photos?|videos?|assets?)\s+"
                r"(?:from|by|provided\s+by|supplied\s+by)|"
                r"we\s+will\s+provide|client\s+provides|team\s+will\s+(?:supply|provide)|"
                r"content\s+owner|copywriter|our\s+team\s+writes|we\s+have\s+the\s+text|"
                r"we\s+have\s+the\s+copy|"
                r"hum\s+denge|hum\s+bhejenge|client\s+dega|team\s+degi|"
                r"(?:copy|content|images?|photos?)\s+hum|"
                r"(?:mera|humara|hamara)\s+content|"
                r"(?:कॉपी|कंटेंट|टेक्स्ट|फोटो|वीडियो|इमेज)\s+"
                r"(?:हम\s+देंगे|क्लाइंट\s+देगा|टीम\s+देगी|हम\s+भेजेंगे|मैं\s+दूंगा|मैं\s+दूँगा|मैं\s+भेजूंगा)|"
                r"हमारे\s+पास\s+(?:कंटेंट|टेक्स्ट|फोटो)|मेरे\s+पास\s+(?:कंटेंट|टेक्स्ट|फोटो)"
            ),
            re.IGNORECASE,
        ),
        "It is unclear who provides or owns the final text, copy, images, or media.",
    ),
    "brand_assets": (
        "brand_assets",
        re.compile(
            _wrap_boundary(
                r"brand\s*kit|brand\s*guide|brand\s*guidelines|style\s*guide|"
                r"logo|logos|colours?|colors?|palette|typography|fonts?|"
                r"figma|design\s*system|brand\s*assets?|rang|"
                r"लोगो|ब्रांड|कलर|रंग|फॉन्ट|फिग्मा|स्टाइल\s*गाइड|पैलेट|डिज़ाइन\s*सिस्टम"
            ),
            re.IGNORECASE,
        ),
        "No existing logo, color palette, typography, or brand guidelines are mentioned.",
    ),
    "definition_of_done": (
        "definition_of_done",
        re.compile(
            _wrap_boundary(
                r"acceptance\s*criteria|definition\s*of\s*done|done\s+when|"
                r"sign-?off|approval|launch\s*checklist|requirements?|metrics?|kpi|kpis|"
                r"lighthouse|seo|responsive|accessibility|manzoori|final\s+approval|"
                r"अप्रूवल|साइन-?ऑफ|स्वीकृति|रिक्वायरमेंट|क्राइटेरिया|रेस्पॉन्सिव|एसईओ"
            ),
            re.IGNORECASE,
        ),
        "No clear completion criteria, sign-off conditions, or acceptance checks are defined.",
    ),
}

# Unambiguous Romanized Hinglish tokens (avoids English collisions like "hi", "main", "par", "me")
_HINGLISH_MARKERS = frozenset(
    {
        "aaj",
        "aap",
        "aapka",
        "aapki",
        "abhi",
        "accha",
        "achha",
        "apna",
        "badhiya",
        "badiya",
        "bahut",
        "banana",
        "banani",
        "banao",
        "banwana",
        "bata",
        "batao",
        "bhej",
        "bhejo",
        "bhai",
        "bohot",
        "chaiye",
        "chahiye",
        "dekh",
        "fatafat",
        "hai",
        "hain",
        "hamara",
        "hoga",
        "hogi",
        "humara",
        "hume",
        "humein",
        "humko",
        "jaldi",
        "jyada",
        "ka",
        "kal",
        "kardo",
        "karna",
        "karni",
        "karo",
        "ke",
        "ki",
        "ko",
        "lekin",
        "lenge",
        "mast",
        "matlab",
        "mein",
        "mera",
        "meri",
        "mujhe",
        "nahi",
        "nhi",
        "parso",
        "parson",
        "phir",
        "rahega",
        "sakta",
        "sakti",
        "sasta",
        "tak",
        "theek",
        "thoda",
        "toh",
        "turant",
        "wala",
        "wali",
        "yaar",
        "zyada",
    }
)

_DEVANAGARI_LETTER_RE = re.compile(r"[\u0904-\u0963\u0966-\u097F]")
_LATIN_LETTER_RE = re.compile(r"[A-Za-z]")
_ASCII_TOKEN_RE = re.compile(r"[A-Za-z]+")


def detect_language(text: str) -> str:
    """Classify request text as 'hi' (Devanagari), 'hinglish' (mixed/Romanized), or 'en'."""
    if not text or not text.strip():
        return "en"

    dev_count = len(_DEVANAGARI_LETTER_RE.findall(text))
    lat_count = len(_LATIN_LETTER_RE.findall(text))
    total_letters = dev_count + lat_count

    if dev_count >= 3 and (lat_count == 0 or dev_count / total_letters >= 0.30):
        return "hi"
    if dev_count >= 1:
        return "hinglish"

    tokens = {tok.lower() for tok in _ASCII_TOKEN_RE.findall(text)}
    marker_hits = tokens & _HINGLISH_MARKERS
    if len(marker_hits) >= 2:
        return "hinglish"
    return "en"


def _spans_overlap(start: int, end: int, used: list[tuple[int, int]]) -> bool:
    """Return True if [start, end) overlaps any already-recorded span."""
    return any(s < end and start < e for s, e in used)


def _normalize_budget_value(amount_str: str, unit: str | None) -> float | None:
    """Parse numeric budget string with optional k/lakh/crore multiplier."""
    try:
        base = float(amount_str.replace(",", ""))
    except ValueError:
        return None
    if not unit:
        return base
    u = unit.lower()
    if u in {"k", "हजार", "हज़ार"}:
        return base * 1_000
    if u in {"lakh", "lakhs", "lac", "lacs", "लाख"}:
        return base * 100_000
    if u == "crore":
        return base * 10_000_000
    return base


def _currency_family(symbol: str) -> str:
    """Group synonymous currency tokens so ₹20k and Rs 20,000 compare cleanly."""
    s = symbol.lower().rstrip(".")
    if s in {"₹", "rs", "inr"}:
        return "INR"
    return "USD"


def find_vague_words(text: str) -> list[AnalysisItem]:
    """Find English, Hinglish, and Hindi vague words/phrases with Unicode-safe offsets."""
    if not text or not text.strip():
        return []

    norm_text, start_map, end_map = _normalize_with_map(text)
    if not norm_text:
        return []

    items: list[AnalysisItem] = []
    used_spans: list[tuple[int, int]] = []

    # ALL_VAGUE_WORDS is sorted longest-phrase-first to prevent overlapping sub-phrase duplicates.
    for word, spec in ALL_VAGUE_WORDS.items():
        norm_word = unicodedata.normalize("NFC", word)
        pattern = re.compile(_wrap_boundary(re.escape(norm_word)), re.IGNORECASE)
        for match in pattern.finditer(norm_text):
            raw_start = start_map[match.start()]
            raw_end = end_map[match.end() - 1]
            if _spans_overlap(raw_start, raw_end, used_spans):
                continue
            used_spans.append((raw_start, raw_end))
            items.append(
                AnalysisItem(
                    label="unclear",
                    category=spec.category,
                    quote=text[raw_start:raw_end],
                    start=raw_start,
                    end=raw_end,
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
        "brand_assets": (
            "Brand or design asset mentioned in the text.",
            "brand_assets_detector",
        ),
        "content_owner": (
            "Content ownership or supply responsibility mentioned.",
            "content_owner_detector",
        ),
        "definition_of_done": (
            "Completion or sign-off criterion mentioned.",
            "definition_of_done_detector",
        ),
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


def _annotate_chronology(
    contradictions: list[ContradictionItem],
    text: str,
    source_units: list[SourceUnit] | None,
) -> list[ContradictionItem]:
    """Attach source labels and flag later chat-thread updates instead of false conflicts."""
    if not source_units:
        return contradictions

    annotated: list[ContradictionItem] = []
    for c in contradictions:
        is_update, label_a, label_b = check_chronological_update(
            source_units, c.quote_a, c.quote_b, text
        )
        explanation = c.explanation
        severity = c.severity
        if is_update and label_a and label_b:
            explanation = (
                f"Updated later in {label_b} (earlier: {label_a}). "
                f"{c.explanation} Confirm whether the later message overrides the earlier one."
            )
            if severity == "high":
                severity = "medium"
        annotated.append(
            c.model_copy(
                update={
                    "is_chronological_update": is_update,
                    "source_a_label": label_a,
                    "source_b_label": label_b,
                    "severity": severity,
                    "explanation": explanation,
                }
            )
        )
    return annotated


def find_contradictions(
    text: str, source_units: list[SourceUnit] | None = None
) -> list[ContradictionItem]:
    """Detect deterministic contradictions, numeric conflicts, and scope-risk tensions."""
    contradictions: list[ContradictionItem] = []

    # 1. Multiple distinct concrete dates
    unique_dates: list[str] = []
    for m in DATE_PATTERN.finditer(text):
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

    # 5. Conflicting page/screen counts (e.g., "5 pages" vs "12 pages")
    seen_counts: dict[int, str] = {}
    for m in PAGE_COUNT_PATTERN.finditer(text):
        count_val = int(m.group(1))
        if count_val not in seen_counts:
            seen_counts[count_val] = m.group(0)
    if len(seen_counts) >= 2:
        first_two = list(seen_counts.values())[:2]
        contradictions.append(
            ContradictionItem(
                type="page_count_conflict",
                quote_a=first_two[0],
                quote_b=first_two[1],
                explanation=(
                    f"Conflicting page/screen counts ('{first_two[0]}' and '{first_two[1]}') appear. "
                    "Confirm the final page/screen count before quoting."
                ),
                severity="high",
            )
        )

    # 6. Conflicting explicit budgets in the same currency (treats ₹20k == ₹20,000)
    seen_budgets: dict[str, dict[float, str]] = {}
    for m in BUDGET_AMOUNT_PATTERN.finditer(text):
        symbol, amount_str, unit = m.groups()
        val = _normalize_budget_value(amount_str, unit)
        if val is None or val <= 0:
            continue
        family = _currency_family(symbol)
        seen_budgets.setdefault(family, {})
        if val not in seen_budgets[family]:
            seen_budgets[family][val] = m.group(0).strip()
    for family, value_map in seen_budgets.items():
        if len(value_map) >= 2:
            first_two = list(value_map.values())[:2]
            contradictions.append(
                ContradictionItem(
                    type="budget_conflict",
                    quote_a=first_two[0],
                    quote_b=first_two[1],
                    explanation=(
                        f"Different {family} budget figures ('{first_two[0]}' and '{first_two[1]}') appear. "
                        "Confirm the approved budget ceiling."
                    ),
                    severity="high",
                )
            )
            break

    return _annotate_chronology(contradictions, text, source_units)


def run_rules_engine(
    text: str, source_units: list[SourceUnit] | None = None
) -> list[AnalysisItem]:
    """Run all deterministic rule detectors on the input text."""
    items = (
        find_confirmed_items(text)
        + find_vague_words(text)
        + find_missing_checklist_items(text)
    )
    if source_units:
        attach_provenance(items, source_units)
    return items