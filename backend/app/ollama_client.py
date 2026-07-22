from __future__ import annotations

from dataclasses import dataclass

import httpx


class OllamaError(RuntimeError):
    """Raised when the local Ollama service cannot generate a response."""


@dataclass(frozen=True, slots=True)
class OllamaResult:
    response: str
    model: str
    total_duration_ms: float | None
    prompt_tokens: int | None
    response_tokens: int | None


class OllamaClient:
    SYSTEM_PROMPT = (
        "You are a helpful assistant. The user's message may contain placeholders "
        "such as [PERSON_1] or [EMAIL_1] because sensitive information was removed "
        "locally. Preserve these placeholders exactly. Never guess, reconstruct, or "
        "request the hidden values unless they are genuinely required for the task."
    )

    def __init__(self, base_url: str, timeout_seconds: float):
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=timeout_seconds)

    async def close(self) -> None:
        await self.client.aclose()

    async def health(self) -> dict[str, object]:
        try:
            response = await self.client.get(f"{self.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            payload = response.json()
            models = [item.get("name") for item in payload.get("models", [])]
            return {"connected": True, "models": [name for name in models if name]}
        except (httpx.HTTPError, ValueError):
            return {"connected": False, "models": []}

    async def generate(self, prompt: str, model: str) -> OllamaResult:
        try:
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "system": self.SYSTEM_PROMPT,
                    "stream": False,
                },
            )
            response.raise_for_status()
            payload = response.json()
        except httpx.ConnectError as exc:
            raise OllamaError(
                "Cannot connect to Ollama. Start Ollama and pull the configured model."
            ) from exc
        except httpx.TimeoutException as exc:
            raise OllamaError("The local model timed out while generating a response.") from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise OllamaError(f"Ollama returned an invalid response: {exc}") from exc

        answer = str(payload.get("response", "")).strip()
        if not answer:
            raise OllamaError("Ollama returned an empty response.")

        duration_ns = payload.get("total_duration")
        return OllamaResult(
            response=answer,
            model=str(payload.get("model") or model),
            total_duration_ms=(float(duration_ns) / 1_000_000 if duration_ns else None),
            prompt_tokens=payload.get("prompt_eval_count"),
            response_tokens=payload.get("eval_count"),
        )
