from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .config import settings


class MessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=settings.max_message_length)
    model: str | None = Field(default=None, max_length=100)

    @field_validator("message")
    @classmethod
    def reject_blank_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message cannot be blank")
        return value


class DetectedEntity(BaseModel):
    text: str
    label: str
    start: int
    end: int
    placeholder: str
    source: Literal["regex", "spacy"]


class OllamaUsage(BaseModel):
    total_duration_ms: float | None = None
    prompt_tokens: int | None = None
    response_tokens: int | None = None


class ProcessResponse(BaseModel):
    sanitized_message: str
    detected_entities: list[DetectedEntity]
    pii_detected: bool
    llm_response: str | None
    llm_status: Literal["generated", "unavailable"]
    warning: str | None = None
    model_used: str
    usage: OllamaUsage | None = None
