from __future__ import annotations

import re

from app.brief_builder import build_brief, build_questions
from app.ingestion import (
    MAX_DOC_CHARS,
    IngestResult,
    attach_provenance,
    ingest_file,
    ingest_text,
    parse_chat_thread,
)
from app.llm_client import LLMClientError, propose_items_with_gemini
from app.rules import detect_language, find_contradictions, run_rules_engine
from app.schemas import (
    AnalysisItem,
    AnalyzeResponse,
    DocumentIngestMeta,
    ResolveResponse,
    SourceUnit,
    TrustStats,
)
from app.verifier import verify_items

MAX_LLM_CHUNK_CHARS = 6_000
MAX_LLM_CHUNKS = 5

_REPLY_HEADER_RE = re.compile(r"(?:^|\n\n)(Client Reply(?:\s+#\d+)?:[ \t]*\n?)")


def merge_and_deduplicate(
    ai_items: list[AnalysisItem],
    rule_items: list[AnalysisItem],
) -> list[AnalysisItem]:
    """Merge verified AI items with rule items without letting rules overwrite AI items."""
    merged: list[AnalysisItem] = []
    seen_spans: set[tuple[int, int]] = set()
    seen_missing_categories: set[str] = set()

    # Add verified AI items first so they take priority
    for item in ai_items:
        if item.quote is not None and item.start is not None and item.end is not None:
            span = (item.start, item.end)
            if span in seen_spans:
                continue
            seen_spans.add(span)
        elif item.label == "missing":
            cat_key = item.category.strip().lower()
            if cat_key in seen_missing_categories:
                continue
            seen_missing_categories.add(cat_key)
        merged.append(item)

    # Add rule items only where the span or missing category is not already flagged
    for item in rule_items:
        if item.quote is not None and item.start is not None and item.end is not None:
            span = (item.start, item.end)
            if span in seen_spans:
                continue
            seen_spans.add(span)
        elif item.label == "missing":
            cat_key = item.category.strip().lower()
            if cat_key in seen_missing_categories:
                continue
            seen_missing_categories.add(cat_key)
        merged.append(item)

    return merged


def _build_default_meta(text: str) -> tuple[list[SourceUnit], DocumentIngestMeta]:
    """Create a single-unit SourceUnit and metadata for plain pasted text."""
    unit = SourceUnit(
        id="u1",
        source_type="paste",
        label="Pasted Request",
        paragraph=1,
        order=1,
        text=text,
        start=0,
        end=len(text),
    )
    meta = DocumentIngestMeta(
        source_type="paste",
        total_units=1,
        total_chars=len(text),
    )
    return [unit], meta


def _build_llm_chunks(
    canonical_text: str,
    source_units: list[SourceUnit],
    max_chunk_chars: int = MAX_LLM_CHUNK_CHARS,
    max_chunks: int = MAX_LLM_CHUNKS,
) -> tuple[list[tuple[str, int]], bool]:
    """Group SourceUnits into LLM-sized slices with exact offsets into canonical_text."""
    if len(canonical_text) <= max_chunk_chars:
        return [(canonical_text, 0)], False

    if len(source_units) <= 1:
        slices: list[tuple[str, int]] = []
        pos = 0
        truncated = False
        while pos < len(canonical_text):
            if len(slices) >= max_chunks:
                truncated = True
                break
            end = min(pos + max_chunk_chars, len(canonical_text))
            slices.append((canonical_text[pos:end], pos))
            pos = end
        return slices, truncated

    chunks: list[tuple[str, int]] = []
    chunk_start = source_units[0].start
    chunk_end = source_units[0].end
    truncated = False

    for unit in source_units[1:]:
        if unit.end - chunk_start <= max_chunk_chars:
            chunk_end = unit.end
        else:
            chunks.append((canonical_text[chunk_start:chunk_end], chunk_start))
            if len(chunks) >= max_chunks:
                truncated = True
                return chunks, truncated
            chunk_start = unit.start
            chunk_end = unit.end

    if len(chunks) < max_chunks:
        chunks.append((canonical_text[chunk_start:chunk_end], chunk_start))
    else:
        truncated = True

    return chunks, truncated


def _run_core_pipeline(
    text: str,
    source_units: list[SourceUnit],
    ingest_meta: DocumentIngestMeta,
) -> AnalyzeResponse:
    """Execute rules, chunked Gemini extraction, quote verification, and assembly."""
    detected_language = detect_language(text)

    # Step 1: Deterministic rules engine + quote verification
    raw_rule_items = run_rules_engine(text, source_units=source_units)
    verified_rule_items = verify_items(text, raw_rule_items, source_units=source_units)

    # Step 2: AI proposals (chunked for large documents), verified verbatim
    mode = "ai"
    notice: str | None = None
    warnings = list(ingest_meta.warnings)
    proposed_ai_items: list[AnalysisItem] = []
    verified_ai_items: list[AnalysisItem] = []

    chunks, llm_truncated = _build_llm_chunks(text, source_units)
    if llm_truncated:
        warnings.append(
            f"Document was long; AI extraction covered the first {MAX_LLM_CHUNKS} chunks "
            "while deterministic rules scanned the full text."
        )

    for chunk_idx, (chunk_text, chunk_offset) in enumerate(chunks):
        try:
            if detected_language != "en":
                chunk_proposed = propose_items_with_gemini(
                    chunk_text, language=detected_language
                )
            else:
                chunk_proposed = propose_items_with_gemini(chunk_text)
        except LLMClientError:
            mode = "basic"
            if chunk_idx == 0:
                notice = "AI unavailable, running Basic mode"
            else:
                notice = "AI unavailable for part of this document, running partial Basic mode"
            break

        proposed_ai_items.extend(chunk_proposed)

        if chunk_offset == 0 and len(chunks) == 1:
            verified_chunk = verify_items(
                text, chunk_proposed, source_units=source_units
            )
        else:
            verified_chunk = verify_items(chunk_text, chunk_proposed)
            shifted_chunk: list[AnalysisItem] = []
            for item in verified_chunk:
                if item.start is not None and item.end is not None:
                    shifted_chunk.append(
                        item.model_copy(
                            update={
                                "start": item.start + chunk_offset,
                                "end": item.end + chunk_offset,
                            }
                        )
                    )
                else:
                    shifted_chunk.append(item)
            verified_chunk = attach_provenance(shifted_chunk, source_units)

        verified_ai_items.extend(verified_chunk)

    # Trust Panel counters (proposed == verified + dropped)
    proposed_count = len(raw_rule_items) + len(proposed_ai_items)
    verified_count = len(verified_rule_items) + len(verified_ai_items)
    dropped_count = proposed_count - verified_count
    trust_stats = TrustStats(
        proposed=proposed_count,
        verified=verified_count,
        dropped=dropped_count,
    )

    # Step 3: Merge verified AI items and rule items without overwriting AI items
    final_items = merge_and_deduplicate(verified_ai_items, verified_rule_items)

    # Step 4: Detect contradictions / scope risks (with chronological update awareness)
    contradictions = find_contradictions(text, source_units=source_units)

    # Step 5: Build draft brief (confirmed only) and prioritised questions
    brief = build_brief(final_items)
    questions = build_questions(final_items, language=detected_language)

    updated_meta = ingest_meta.model_copy(
        update={
            "warnings": warnings,
            "truncated": ingest_meta.truncated or llm_truncated,
        }
    )

    return AnalyzeResponse(
        mode=mode,  # type: ignore[arg-type]
        notice=notice,
        items=final_items,
        questions=questions,
        brief=brief,
        contradictions=contradictions,
        trust_stats=trust_stats,
        source_text=text,
        source_units=source_units,
        ingest_meta=updated_meta,
    )


def run_analysis_from_ingest(ingest_result: IngestResult) -> AnalyzeResponse:
    """Analyze an already-parsed document or chat thread with provenance."""
    return _run_core_pipeline(
        text=ingest_result.combined_text,
        source_units=ingest_result.units,
        ingest_meta=ingest_result.meta,
    )


def run_file_analysis_pipeline(filename: str | None, data: bytes) -> AnalyzeResponse:
    """Parse an uploaded .pdf, .docx, .txt, or .md file in memory and analyze it."""
    ingest_result = ingest_file(filename, data)
    return run_analysis_from_ingest(ingest_result)


def run_analysis_pipeline(
    text: str,
    source_units: list[SourceUnit] | None = None,
    ingest_meta: DocumentIngestMeta | None = None,
    auto_ingest: bool = True,
) -> AnalyzeResponse:
    """Run the stateless BriefReady pipeline with Gemini + Quote Verifier + Rules fallback."""
    if source_units is not None and ingest_meta is not None:
        return _run_core_pipeline(text, source_units, ingest_meta)

    if auto_ingest and parse_chat_thread(text) is not None:
        ingest_result = ingest_text(text, max_chars=MAX_DOC_CHARS)
        return run_analysis_from_ingest(ingest_result)

    units, meta = _build_default_meta(text)
    return _run_core_pipeline(text, units, meta)


def _build_resolve_units(
    original_text: str, reply_text: str
) -> tuple[str, list[SourceUnit], DocumentIngestMeta]:
    """Combine original request and client reply while preserving Reply #N provenance."""
    orig = original_text.strip()
    reply = reply_text.strip()

    header_matches = list(_REPLY_HEADER_RE.finditer(orig))
    reply_num = len(header_matches) + 1
    reply_header = "Client Reply:" if reply_num == 1 else f"Client Reply #{reply_num}:"

    prefix = f"{orig}\n\n{reply_header}\n"
    combined_text = f"{prefix}{reply}"

    units: list[SourceUnit] = []
    if not header_matches:
        units.append(
            SourceUnit(
                id="u1",
                source_type="chat_thread",
                label="Original Request",
                order=1,
                text=orig,
                start=0,
                end=len(orig),
            )
        )
    else:
        first_end = len(orig[: header_matches[0].start(1)].rstrip())
        if first_end > 0:
            units.append(
                SourceUnit(
                    id=f"u{len(units) + 1}",
                    source_type="chat_thread",
                    label="Original Request",
                    order=len(units) + 1,
                    text=orig[:first_end],
                    start=0,
                    end=first_end,
                )
            )

        for idx, match in enumerate(header_matches):
            seg_start = match.end(1)
            seg_limit = (
                header_matches[idx + 1].start(1)
                if idx + 1 < len(header_matches)
                else len(orig)
            )
            raw_seg = orig[seg_start:seg_limit]
            lead_trim = len(raw_seg) - len(raw_seg.lstrip())
            seg_text = raw_seg.strip()
            if not seg_text:
                continue
            actual_start = seg_start + lead_trim
            actual_end = actual_start + len(seg_text)
            units.append(
                SourceUnit(
                    id=f"u{len(units) + 1}",
                    source_type="chat_thread",
                    label=f"Reply #{idx + 1} · Client",
                    sender="Client",
                    order=len(units) + 1,
                    text=seg_text,
                    start=actual_start,
                    end=actual_end,
                )
            )

    reply_start = len(prefix)
    reply_end = reply_start + len(reply)
    units.append(
        SourceUnit(
            id=f"u{len(units) + 1}",
            source_type="chat_thread",
            label=f"Reply #{reply_num} · Client",
            sender="Client",
            order=len(units) + 1,
            text=reply,
            start=reply_start,
            end=reply_end,
        )
    )

    meta = DocumentIngestMeta(
        source_type="chat_thread",
        total_units=len(units),
        total_chars=len(combined_text),
    )
    return combined_text, units, meta


def run_resolve_pipeline(original_text: str, reply_text: str) -> ResolveResponse:
    """Re-analyze original request + client reply and report which gaps were resolved."""
    before_missing = {
        item.category.strip().lower()
        for item in run_rules_engine(original_text)
        if item.label == "missing"
    }

    combined_text, units, meta = _build_resolve_units(original_text, reply_text)
    updated = _run_core_pipeline(combined_text, units, meta)

    after_missing = {
        item.category.strip().lower()
        for item in updated.items
        if item.label == "missing"
    }
    resolved_categories = sorted(before_missing - after_missing)

    return ResolveResponse(
        mode=updated.mode,
        notice=updated.notice,
        items=updated.items,
        questions=updated.questions,
        brief=updated.brief,
        contradictions=updated.contradictions,
        trust_stats=updated.trust_stats,
        source_text=updated.source_text,
        source_units=updated.source_units,
        ingest_meta=updated.ingest_meta,
        resolved_categories=resolved_categories,
        remaining_questions_count=len(updated.questions),
    )