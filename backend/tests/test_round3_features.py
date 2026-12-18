import io

from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.ingestion import MAX_FILE_BYTES, ingest_text
from app.llm_client import LLMClientError, _strip_json_fences
from app.main import app
from app.pipeline import (
    _build_llm_chunks,
    run_analysis_pipeline,
    run_resolve_pipeline,
)
from app.rules import detect_language, find_contradictions, find_vague_words
from app.schemas import AnalysisItem, SourceUnit
from app.verifier import find_quote_occurrences_with_mode, verify_items


def _disable_llm(monkeypatch):
    def _fail(*_args, **_kwargs):
        raise LLMClientError("Mocked offline mode")

    monkeypatch.setattr("app.pipeline.propose_items_with_gemini", _fail)


def _make_docx_bytes(paragraphs: list[str], table_row: tuple[str, str] | None = None) -> bytes:
    buf = io.BytesIO()
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table_row:
        table = doc.add_table(rows=1, cols=2)
        table.rows[0].cells[0].text = table_row[0]
        table.rows[0].cells[1].text = table_row[1]
    doc.save(buf)
    return buf.getvalue()


def _make_blank_pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_unicode_decomposed_devanagari_alignment():
    original = "हमें वेबसाइट \u095eास्ट चाहिए।"  # precomposed फ़ (U+095E)
    quote = "\u092b\u093cास्ट"  # decomposed फ + nukta (U+092B + U+093C)

    matches = find_quote_occurrences_with_mode(original, quote)
    assert len(matches) == 1
    start, end, matched, match_type = matches[0]
    assert match_type == "normalized"
    assert matched == original[start:end]
    assert matched == "\u095eास्ट"


def test_smart_punctuation_and_invisible_char_alignment():
    original = "We need a \u201cmodern\u201d\u200b site\u2014fast\u2026"
    quote = 'We need a "modern" site-fast...'

    matches = find_quote_occurrences_with_mode(original, quote)
    assert len(matches) == 1
    start, end, matched, match_type = matches[0]
    assert match_type == "normalized"
    assert matched == original[start:end]


def test_verify_items_attaches_source_provenance():
    original = "Intro.    Need a modern site."
    unit = SourceUnit(
        id="u2",
        source_type="pdf",
        label="Page 2, Para 1",
        order=2,
        text="Need a modern site.",
        start=10,
        end=29,
    )
    item = AnalysisItem(
        label="unclear",
        category="brand_assets",
        quote="modern",
        reason="Subjective term",
    )
    verified = verify_items(original, [item], source_units=[unit])
    assert len(verified) == 1
    assert verified[0].match_type == "exact"
    assert verified[0].source_unit_id == "u2"
    assert verified[0].source_label == "Page 2, Para 1"


def test_detect_language_english_hinglish_hindi():
    assert detect_language("We need a modern website by October 15.") == "en"
    assert (
        detect_language("Bhai humein ek website banani hai, jaldi chahiye.")
        == "hinglish"
    )
    assert (
        detect_language("हमें एक नई वेबसाइट बनानी है जो जल्दी तैयार हो जाए।")
        == "hi"
    )


def test_hinglish_and_hindi_vague_words_no_overlapping_duplicates():
    hinglish_items = find_vague_words("Humein achha sa design jaldi chahiye.")
    hinglish_quotes = [i.quote.lower() for i in hinglish_items if i.quote]
    assert "achha sa" in hinglish_quotes
    assert "achha" not in hinglish_quotes
    assert "jaldi" in hinglish_quotes

    hindi_items = find_vague_words("हमें अच्छा सा डिज़ाइन जल्द से जल्द चाहिए।")
    hindi_quotes = [i.quote for i in hindi_items if i.quote]
    assert "अच्छा सा" in hindi_quotes
    assert "जल्द से जल्द" in hindi_quotes


def test_hindi_pipeline_returns_hindi_questions(monkeypatch):
    _disable_llm(monkeypatch)
    res = run_analysis_pipeline("हमें एक वेबसाइट चाहिए, अच्छा सा डिज़ाइन और जल्दी बना दो।")
    assert res.mode == "basic"
    assert len(res.questions) > 0
    assert any(
        any("\u0900" <= ch <= "\u097f" for ch in q.question)
        for q in res.questions
    )


def test_page_count_and_budget_contradictions():
    text = "We need 5 pages and budget is ₹20k. Later: make it 12 pages, max ₹50,000."
    contradictions = find_contradictions(text)
    types = {c.type for c in contradictions}
    assert "page_count_conflict" in types
    assert "budget_conflict" in types

    equal_budget_text = "Budget is ₹20k (that means Rs 20,000 total)."
    assert not any(
        c.type == "budget_conflict" for c in find_contradictions(equal_budget_text)
    )


def test_whatsapp_thread_chronological_update():
    chat = (
        "12/10/26, 10:00 AM - Rahul: We need a 5 pages website.\n"
        "12/10/26, 11:30 AM - Rahul: Actually make it 12 pages."
    )
    ingested = ingest_text(chat)
    assert ingested.meta.source_type == "chat_thread"
    assert len(ingested.units) == 2

    contradictions = find_contradictions(
        ingested.combined_text, source_units=ingested.units
    )
    page_conflicts = [c for c in contradictions if c.type == "page_count_conflict"]
    assert len(page_conflicts) == 1
    assert page_conflicts[0].is_chronological_update is True
    assert page_conflicts[0].source_a_label == "Msg #1 · Rahul"
    assert page_conflicts[0].source_b_label == "Msg #2 · Rahul"
    assert page_conflicts[0].severity == "medium"


def test_strip_json_fences():
    fenced = '```json\n{"items": []}\n```'
    assert _strip_json_fences(fenced) == '{"items": []}'


def test_llm_chunking_tracks_offsets():
    u1 = SourceUnit(
        id="u1",
        source_type="pdf",
        label="Page 1, Para 1",
        order=1,
        text="A" * 4000,
        start=0,
        end=4000,
    )
    u2 = SourceUnit(
        id="u2",
        source_type="pdf",
        label="Page 2, Para 1",
        order=2,
        text="B" * 4000,
        start=4002,
        end=8002,
    )
    full_text = f"{u1.text}\n\n{u2.text}"
    chunks, truncated = _build_llm_chunks(full_text, [u1, u2])
    assert truncated is False
    assert len(chunks) == 2
    assert chunks[0][1] == 0
    assert chunks[1][1] == 4002
    assert full_text[chunks[1][1] : chunks[1][1] + 5] == "BBBBB"


def test_api_analyze_file_docx_and_txt_chat(monkeypatch):
    _disable_llm(monkeypatch)
    client = TestClient(app)

    docx_bytes = _make_docx_bytes(
        ["We need a website launch by 20 Nov 2026."],
        table_row=("Scope", "5 pages and blog"),
    )
    resp = client.post(
        "/analyze-file",
        files={
            "file": (
                "brief.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["ingest_meta"]["source_type"] == "docx"
    assert any(i["source_label"] == "Para 1" for i in body["items"] if i["quote"])
    assert not any(
        i["label"] == "missing" and i["category"] == "scope" for i in body["items"]
    )

    chat_bytes = (
        "12/10/26, 10:00 AM - Client: We need a website.\n"
        "12/10/26, 10:15 AM - Designer: Share your logo and deadline.\n"
    ).encode("utf-8")
    chat_resp = client.post(
        "/analyze-file",
        files={"file": ("whatsapp.txt", chat_bytes, "text/plain")},
    )
    assert chat_resp.status_code == 200
    chat_body = chat_resp.json()
    assert chat_body["ingest_meta"]["source_type"] == "chat_thread"


def test_api_analyze_file_rejections():
    client = TestClient(app)

    unsupported = client.post(
        "/analyze-file",
        files={"file": ("photo.png", b"fake", "image/png")},
    )
    assert unsupported.status_code == 415

    empty = client.post(
        "/analyze-file",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty.status_code == 400

    oversized = client.post(
        "/analyze-file",
        files={"file": ("huge.txt", b"x" * (MAX_FILE_BYTES + 1), "text/plain")},
    )
    assert oversized.status_code == 413

    corrupt_pdf = client.post(
        "/analyze-file",
        files={"file": ("broken.pdf", b"%PDF-broken", "application/pdf")},
    )
    assert corrupt_pdf.status_code == 422

    blank_pdf = client.post(
        "/analyze-file",
        files={"file": ("scan.pdf", _make_blank_pdf_bytes(), "application/pdf")},
    )
    assert blank_pdf.status_code == 422
    assert "scanned" in blank_pdf.json()["detail"].lower()


def test_multi_turn_resolve_tracks_reply_provenance_and_updates(monkeypatch):
    _disable_llm(monkeypatch)

    step1 = run_resolve_pipeline(
        "We need a website.",
        "We need 5 pages and a Figma brand kit.",
    )
    assert "brand_assets" in step1.resolved_categories
    assert "scope" in step1.resolved_categories
    assert any(
        i.source_label == "Reply #1 · Client" for i in step1.items if i.quote
    )

    step2 = run_resolve_pipeline(
        step1.source_text or "",
        "Launch date is 15 Nov 2026 and we have 8 pages now.",
    )
    assert "deadline" in step2.resolved_categories
    assert any(
        i.source_label == "Reply #2 · Client" for i in step2.items if i.quote
    )
    page_conflicts = [
        c for c in step2.contradictions if c.type == "page_count_conflict"
    ]
    assert len(page_conflicts) == 1
    assert page_conflicts[0].is_chronological_update is True