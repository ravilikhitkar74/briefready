from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.ingestion import IngestError, MAX_FILE_BYTES
from app.pipeline import (
    run_analysis_pipeline,
    run_file_analysis_pipeline,
    run_resolve_pipeline,
)
from app.schemas import AnalyzeRequest, AnalyzeResponse, ResolveRequest, ResolveResponse

# Create the FastAPI application instance
app = FastAPI(title="BriefReady Backend")

# Allow requests from configured frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    """Return a clean 500 JSON message without leaking internal tracebacks or user text."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred while processing the request."},
    )


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return a simple health status response."""
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_request(payload: AnalyzeRequest) -> AnalyzeResponse:
    """Validate client request text and return structured brief analysis (stateless)."""
    raw_text = payload.text

    if not raw_text or not raw_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Request text must not be empty.",
        )

    if len(raw_text) > settings.max_input_chars:
        raise HTTPException(
            status_code=422,
            detail=f"Request text exceeds maximum length of {settings.max_input_chars} characters.",
        )

    return run_analysis_pipeline(raw_text)


@app.post("/analyze-file", response_model=AnalyzeResponse)
async def analyze_file_request(file: UploadFile = File(...)) -> AnalyzeResponse:
    """Validate and analyze an uploaded .pdf, .docx, .txt, or .md file strictly in memory."""
    try:
        # Read at most MAX_FILE_BYTES + 1 so oversized uploads are rejected early
        data = await file.read(MAX_FILE_BYTES + 1)
    finally:
        await file.close()

    if len(data) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 5 MB upload limit. Please upload a smaller file.",
        )

    try:
        return await run_in_threadpool(run_file_analysis_pipeline, file.filename, data)
    except IngestError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@app.post("/resolve", response_model=ResolveResponse)
def resolve_request(payload: ResolveRequest) -> ResolveResponse:
    """Re-run analysis with a client reply to resolve missing/unclear items."""
    if not payload.original_text or not payload.original_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Original text must not be empty.",
        )

    if not payload.reply_text or not payload.reply_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Reply text must not be empty.",
        )

    if len(payload.original_text) + len(payload.reply_text) > settings.max_input_chars * 2:
        raise HTTPException(
            status_code=422,
            detail=f"Combined text exceeds maximum length of {settings.max_input_chars * 2} characters.",
        )

    return run_resolve_pipeline(payload.original_text, payload.reply_text)