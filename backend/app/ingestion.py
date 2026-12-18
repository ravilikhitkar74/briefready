from __future__ import annotations

from dataclasses import dataclass
import io
from pathlib import Path
import re
import zipfile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.schemas import AnalysisItem, DocumentIngestMeta, SourceType, SourceUnit

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PDF_PAGES = 25
MAX_PASTE_CHARS = 5_000
MAX_DOC_CHARS = 30_000
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

# WhatsApp iOS: [12/10/2026, 10:15 am] Rahul: Hello
_WA_IOS_RE = re.compile(
    r"^\[(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}),?\s+"
    r"(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[aApP][mM])?)\]\s+"
    r"([^:\n]{1,60}):\s*(.*)$"
)
# WhatsApp Android: 12/10/26, 10:15 AM - Rahul: Hello
_WA_ANDROID_RE = re.compile(
    r"^(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}),?\s+"
    r"(\d{1,2}:\d{2}(?::\d{2})?\s*(?:[aApP][mM])?)\s*[-–—]\s*"
    r"([^:\n]{1,60}):\s*(.*)$"
)
# Generic chat line: Rahul (10:15 AM): Hello  OR  Rahul: Hello
_SIMPLE_CHAT_RE = re.compile(
    r"^([A-Za-z\u0900-\u097F][A-Za-z0-9\u0900-\u097F ._-]{0,28})"
    r"(?:\s*\(([^)]{1,24})\))?:\s+(.+)$"
)
# Email header line: From: client@example.com
_EMAIL_FROM_RE = re.compile(r"^From:\s*(.+)$", re.IGNORECASE)
_EMAIL_DATE_RE = re.compile(r"^Date:\s*(.+)$", re.IGNORECASE)

# Headings commonly found in normal briefs so they are not misread as chat senders
_NON_SENDER_LABELS = {
    "assets",
    "brand",
    "budget",
    "cc",
    "constraints",
    "content",
    "date",
    "deadline",
    "deliverable",
    "deliverables",
    "features",
    "from",
    "goal",
    "goals",
    "note",
    "notes",
    "output",
    "pages",
    "priority",
    "project",
    "requirements",
    "scope",
    "status",
    "subject",
    "summary",
    "timeline",
    "to",
}


class IngestError(ValueError):
    """Raised when uploaded files or pasted text cannot be safely parsed."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class IngestResult:
    """Canonical combined text paired with indexed provenance units."""

    combined_text: str
    units: list[SourceUnit]
    meta: DocumentIngestMeta


def _split_paragraphs(text: str) -> list[str]:
    """Split raw text into clean non-empty paragraphs."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    parts = [p.strip() for p in re.split(r"\n\s*\n+", normalized) if p.strip()]
    return parts


def _clean_filename(filename: str | None) -> str:
    """Strip any directory components from an uploaded filename."""
    return Path(filename or "uploaded_file").name


def _assemble_units(
    raw_units: list[dict],
    source_type: SourceType,
    filename: str | None,
    max_chars: int,
    total_pages: int | None = None,
    warnings: list[str] | None = None,
    truncated: bool = False,
) -> IngestResult:
    """Join units into one canonical string with exact [start:end] offsets."""
    all_warnings = list(warnings or [])
    assembled_units: list[SourceUnit] = []
    chunks: list[str] = []
    cursor = 0

    for raw in raw_units:
        text = (raw.get("text") or "").strip()
        if not text:
            continue

        sep_len = 2 if chunks else 0  # "\n\n" between units
        projected = cursor + sep_len + len(text)

        if projected > max_chars:
            truncated = True
            if not chunks:
                text = text[:max_chars].rstrip()
                all_warnings.append(
                    f"Input exceeded {max_chars:,} characters and was trimmed."
                )
            else:
                all_warnings.append(
                    f"Input exceeded {max_chars:,} characters; later sections were skipped."
                )
                break

        if chunks:
            cursor += 2  # "\n\n"

        start = cursor
        end = start + len(text)
        order = len(assembled_units) + 1

        assembled_units.append(
            SourceUnit(
                id=f"u{order}",
                source_type=source_type,
                label=raw["label"],
                filename=filename,
                page=raw.get("page"),
                paragraph=raw.get("paragraph"),
                sender=raw.get("sender"),
                timestamp=raw.get("timestamp"),
                order=order,
                text=text,
                start=start,
                end=end,
            )
        )
        chunks.append(text)
        cursor = end

    combined_text = "\n\n".join(chunks)
    if not assembled_units:
        raise IngestError(
            "No readable text was found in this input.", status_code=422
        )

    meta = DocumentIngestMeta(
        source_type=source_type,
        filename=filename,
        total_units=len(assembled_units),
        total_pages=total_pages,
        total_chars=len(combined_text),
        truncated=truncated,
        warnings=all_warnings,
    )
    return IngestResult(combined_text=combined_text, units=assembled_units, meta=meta)


def parse_chat_thread(text: str) -> list[dict] | None:
    """Detect WhatsApp, email, or multi-sender chat threads; return units if found."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    # 1. Try WhatsApp iOS / Android timestamped lines
    wa_units: list[dict] = []
    current: dict | None = None
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        match = _WA_IOS_RE.match(stripped) or _WA_ANDROID_RE.match(stripped)
        if match:
            date_str, time_str, sender, body = match.groups()
            if "end-to-end encrypted" in body.lower():
                continue
            if current and current["text"].strip():
                wa_units.append(current)
            ts = f"{date_str} {time_str}".strip()
            msg_num = len(wa_units) + 1
            current = {
                "label": f"Msg #{msg_num} · {sender.strip()}",
                "sender": sender.strip(),
                "timestamp": ts,
                "text": body.strip(),
            }
        elif current is not None:
            current["text"] = f"{current['text']}\n{stripped}".strip()

    if current and current["text"].strip():
        wa_units.append(current)
    if len(wa_units) >= 2:
        return wa_units

    # 2. Try forwarded email thread blocks (at least 2 "From:" lines)
    from_hits = [i for i, line in enumerate(lines) if _EMAIL_FROM_RE.match(line.strip())]
    if len(from_hits) >= 2:
        email_units: list[dict] = []
        for idx, start_i in enumerate(from_hits):
            end_i = from_hits[idx + 1] if idx + 1 < len(from_hits) else len(lines)
            block = [ln.strip() for ln in lines[start_i:end_i] if ln.strip()]
            from_match = _EMAIL_FROM_RE.match(block[0])
            sender = from_match.group(1).strip()[:50] if from_match else f"Sender {idx + 1}"
            timestamp = None
            body_lines: list[str] = []
            for ln in block[1:]:
                date_match = _EMAIL_DATE_RE.match(ln)
                if date_match and timestamp is None:
                    timestamp = date_match.group(1).strip()
                    continue
                if re.match(r"^(To|Cc|Subject):", ln, re.IGNORECASE) and not body_lines:
                    continue
                body_lines.append(ln)
            body_text = "\n".join(body_lines).strip()
            if body_text:
                msg_num = len(email_units) + 1
                email_units.append(
                    {
                        "label": f"Email #{msg_num} · {sender}",
                        "sender": sender,
                        "timestamp": timestamp,
                        "text": body_text,
                    }
                )
        if len(email_units) >= 2:
            return email_units

    # 3. Try simple chat dumps ("Rahul: ...", "Client (10:15): ...")
    simple_units: list[dict] = []
    current = None
    matched_headers = 0
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        match = _SIMPLE_CHAT_RE.match(stripped)
        if match and match.group(1).strip().lower() not in _NON_SENDER_LABELS:
            sender, ts, body = match.groups()
            matched_headers += 1
            if current and current["text"].strip():
                simple_units.append(current)
            msg_num = len(simple_units) + 1
            current = {
                "label": f"Msg #{msg_num} · {sender.strip()}",
                "sender": sender.strip(),
                "timestamp": ts.strip() if ts else None,
                "text": body.strip(),
            }
        elif current is not None:
            current["text"] = f"{current['text']}\n{stripped}".strip()

    if current and current["text"].strip():
        simple_units.append(current)
    distinct_senders = {u["sender"].lower() for u in simple_units if u.get("sender")}
    if matched_headers >= 2 and len(simple_units) >= 2 and len(distinct_senders) >= 2:
        return simple_units

    return None


def parse_pdf_bytes(data: bytes) -> tuple[list[dict], int, list[str], bool]:
    """Extract paragraph-indexed text from an in-memory PDF."""
    warnings: list[str] = []
    truncated = False

    try:
        reader = PdfReader(io.BytesIO(data))
    except (PdfReadError, Exception) as exc:
        raise IngestError(
            "Could not read this PDF. The file may be corrupted or invalid.",
            status_code=422,
        ) from exc

    if reader.is_encrypted:
        raise IngestError(
            "This PDF is password-protected. Please upload an unlocked copy.",
            status_code=400,
        )

    total_pages = len(reader.pages)
    if total_pages == 0:
        raise IngestError("This PDF has no pages.", status_code=422)

    pages_to_read = reader.pages[:MAX_PDF_PAGES]
    if total_pages > MAX_PDF_PAGES:
        truncated = True
        warnings.append(
            f"PDF has {total_pages} pages; only the first {MAX_PDF_PAGES} pages were analyzed."
        )

    raw_units: list[dict] = []
    for page_num, page in enumerate(pages_to_read, start=1):
        try:
            page_text = page.extract_text() or ""
        except Exception:
            warnings.append(f"Skipped Page {page_num} because text could not be extracted.")
            continue

        paragraphs = _split_paragraphs(page_text)
        for para_num, para_text in enumerate(paragraphs, start=1):
            raw_units.append(
                {
                    "label": f"Page {page_num}, Para {para_num}",
                    "page": page_num,
                    "paragraph": para_num,
                    "text": para_text,
                }
            )

    if not raw_units:
        raise IngestError(
            "No selectable text was found in this PDF. It looks like a scanned or image-only PDF; OCR is not supported in this version.",
            status_code=422,
        )

    return raw_units, total_pages, warnings, truncated


def parse_docx_bytes(data: bytes) -> tuple[list[dict], list[str]]:
    """Extract paragraph and table-row text from an in-memory .docx file."""
    warnings: list[str] = []

    try:
        doc = Document(io.BytesIO(data))
    except (PackageNotFoundError, zipfile.BadZipFile, Exception) as exc:
        raise IngestError(
            "Could not read this Word document. Please upload a valid .docx file.",
            status_code=422,
        ) from exc

    raw_units: list[dict] = []
    para_num = 0
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        para_num += 1
        raw_units.append(
            {
                "label": f"Para {para_num}",
                "paragraph": para_num,
                "text": text,
            }
        )

    for table_idx, table in enumerate(doc.tables, start=1):
        for row_idx, row in enumerate(table.rows, start=1):
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            cells = [c for c in cells if c]
            if not cells:
                continue
            raw_units.append(
                {
                    "label": f"Table {table_idx}, Row {row_idx}",
                    "text": " | ".join(cells),
                }
            )

    if not raw_units:
        raise IngestError(
            "This Word document contains no readable text.", status_code=422
        )

    return raw_units, warnings


def parse_text_bytes(data: bytes) -> tuple[list[dict], bool, list[str]]:
    """Decode uploaded .txt/.md bytes and detect chat threads or paragraphs."""
    warnings: list[str] = []
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1", errors="replace")
        warnings.append("File was not UTF-8; decoded using Latin-1 fallback.")

    if not text.strip():
        raise IngestError("The uploaded text file is empty.", status_code=422)

    chat_units = parse_chat_thread(text)
    if chat_units is not None:
        return chat_units, True, warnings

    paragraphs = _split_paragraphs(text)
    raw_units = [
        {"label": f"Para {idx}", "paragraph": idx, "text": p}
        for idx, p in enumerate(paragraphs, start=1)
    ]
    return raw_units, False, warnings


def ingest_text(raw_text: str, max_chars: int = MAX_PASTE_CHARS) -> IngestResult:
    """Ingest pasted text, automatically splitting multi-message chat threads."""
    cleaned = (raw_text or "").strip()
    if not cleaned:
        raise IngestError(
            "Please paste a client request before analyzing.", status_code=400
        )

    chat_units = parse_chat_thread(cleaned)
    if chat_units is not None:
        return _assemble_units(
            raw_units=chat_units,
            source_type="chat_thread",
            filename=None,
            max_chars=max(max_chars, MAX_DOC_CHARS),
        )

    return _assemble_units(
        raw_units=[{"label": "Pasted Request", "paragraph": 1, "text": cleaned}],
        source_type="paste",
        filename=None,
        max_chars=max_chars,
    )


def ingest_file(filename: str | None, data: bytes) -> IngestResult:
    """Validate and parse an uploaded .pdf, .docx, .txt, or .md file in memory."""
    safe_name = _clean_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise IngestError(
            f"Unsupported file type '{ext or 'unknown'}'. Upload a .pdf, .docx, .txt, or .md file.",
            status_code=415,
        )

    if not data:
        raise IngestError("The uploaded file is empty.", status_code=400)

    if len(data) > MAX_FILE_BYTES:
        raise IngestError(
            "File exceeds the 5 MB upload limit. Please upload a smaller file.",
            status_code=413,
        )

    if ext == ".pdf":
        raw_units, total_pages, warnings, truncated = parse_pdf_bytes(data)
        return _assemble_units(
            raw_units=raw_units,
            source_type="pdf",
            filename=safe_name,
            max_chars=MAX_DOC_CHARS,
            total_pages=total_pages,
            warnings=warnings,
            truncated=truncated,
        )

    if ext == ".docx":
        raw_units, warnings = parse_docx_bytes(data)
        return _assemble_units(
            raw_units=raw_units,
            source_type="docx",
            filename=safe_name,
            max_chars=MAX_DOC_CHARS,
            warnings=warnings,
        )

    raw_units, is_thread, warnings = parse_text_bytes(data)
    source_type: SourceType = (
        "chat_thread" if is_thread else ("md" if ext == ".md" else "txt")
    )
    return _assemble_units(
        raw_units=raw_units,
        source_type=source_type,
        filename=safe_name,
        max_chars=MAX_DOC_CHARS,
        warnings=warnings,
    )


def find_source_unit(
    units: list[SourceUnit], start: int | None, end: int | None
) -> SourceUnit | None:
    """Return the SourceUnit containing or overlapping [start:end] best."""
    if not units or start is None or end is None:
        return None

    for unit in units:
        if unit.start <= start and end <= unit.end:
            return unit

    best_unit: SourceUnit | None = None
    best_overlap = 0
    for unit in units:
        overlap = max(0, min(end, unit.end) - max(start, unit.start))
        if overlap > best_overlap:
            best_overlap = overlap
            best_unit = unit
    return best_unit


def attach_provenance(
    items: list[AnalysisItem], units: list[SourceUnit]
) -> list[AnalysisItem]:
    """Tag each item with its matching source_unit_id and source_label."""
    if not units:
        return items
    for item in items:
        unit = find_source_unit(units, item.start, item.end)
        if unit is not None:
            item.source_unit_id = unit.id
            item.source_label = unit.label
    return items


def check_chronological_update(
    units: list[SourceUnit],
    quote_a: str,
    quote_b: str,
    combined_text: str,
) -> tuple[bool, str | None, str | None]:
    """Check whether quote_b comes from a later chat message than quote_a."""
    if not units or not quote_a or not quote_b:
        return False, None, None

    pos_a = combined_text.find(quote_a)
    pos_b = combined_text.find(quote_b)
    if pos_b == pos_a and pos_a != -1:
        next_pos = combined_text.find(quote_b, pos_a + len(quote_a))
        if next_pos != -1:
            pos_b = next_pos

    unit_a = (
        find_source_unit(units, pos_a, pos_a + len(quote_a)) if pos_a != -1 else None
    )
    unit_b = (
        find_source_unit(units, pos_b, pos_b + len(quote_b)) if pos_b != -1 else None
    )

    label_a = unit_a.label if unit_a else None
    label_b = unit_b.label if unit_b else None

    is_update = (
        unit_a is not None
        and unit_b is not None
        and unit_a.source_type == "chat_thread"
        and unit_b.order > unit_a.order
    )
    return is_update, label_a, label_b