from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.ollama_client import OllamaResult


async def fake_generate(prompt: str, model: str) -> OllamaResult:
    return OllamaResult(
        response=f"Processed: {prompt}",
        model=model,
        total_duration_ms=12.5,
        prompt_tokens=8,
        response_tokens=4,
    )


def test_process_endpoint_sanitizes_before_generation() -> None:
    with TestClient(app) as client:
        client.app.state.ollama.generate = fake_generate
        response = client.post(
            "/api/process",
            json={"message": "Email me at rohan@example.com", "model": "test-model"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["sanitized_message"] == "Email me at [EMAIL_1]"
    assert "rohan@example.com" not in payload["llm_response"]
    assert payload["llm_status"] == "generated"
    assert payload["usage"]["prompt_tokens"] == 8


def test_rejects_blank_message() -> None:
    with TestClient(app) as client:
        response = client.post("/api/process", json={"message": "   "})
    assert response.status_code == 422
