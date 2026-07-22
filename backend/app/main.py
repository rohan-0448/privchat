from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .models import OllamaUsage, ProcessResponse, MessageRequest
from .ollama_client import OllamaClient, OllamaError
from .pii_detector import PIIDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("privchat")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    detector = PIIDetector(settings.spacy_model)
    ollama = OllamaClient(
        base_url=settings.ollama_base_url,
        timeout_seconds=settings.ollama_timeout_seconds,
    )
    app.state.detector = detector
    app.state.ollama = ollama

    if detector.spacy_available:
        logger.info("Loaded spaCy model: %s", settings.spacy_model)
    else:
        logger.warning(
            "spaCy model %s is unavailable; running structured-pattern detection only",
            settings.spacy_model,
        )

    yield
    await ollama.close()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Local-first PII detection and prompt sanitization for Ollama.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health")
async def health(request: Request) -> dict[str, object]:
    detector: PIIDetector = request.app.state.detector
    ollama: OllamaClient = request.app.state.ollama
    ollama_health = await ollama.health()

    return {
        "api_status": "healthy",
        "privacy_mode": "local-only",
        "spacy_model": settings.spacy_model,
        "spacy_loaded": detector.spacy_available,
        "ollama_connected": ollama_health["connected"],
        "available_models": ollama_health["models"],
    }


@app.post("/api/process", response_model=ProcessResponse)
async def process_message(
    payload: MessageRequest,
    request: Request,
) -> ProcessResponse:
    detector: PIIDetector = request.app.state.detector
    ollama: OllamaClient = request.app.state.ollama

    entities, sanitized_message = detector.process(payload.message)
    model = payload.model or settings.ollama_model

    try:
        result = await ollama.generate(sanitized_message, model)
        usage = OllamaUsage(
            total_duration_ms=result.total_duration_ms,
            prompt_tokens=result.prompt_tokens,
            response_tokens=result.response_tokens,
        )
        return ProcessResponse(
            sanitized_message=sanitized_message,
            detected_entities=entities,
            pii_detected=bool(entities),
            llm_response=result.response,
            llm_status="generated",
            model_used=result.model,
            usage=usage,
        )
    except OllamaError as exc:
        # Sanitization still succeeds, making the privacy layer testable even
        # when the local model is not running.
        return ProcessResponse(
            sanitized_message=sanitized_message,
            detected_entities=entities,
            pii_detected=bool(entities),
            llm_response=None,
            llm_status="unavailable",
            warning=str(exc),
            model_used=model,
        )
