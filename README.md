# PrivChat — Privacy-Aware Local LLM Interface

[![Tests](https://github.com/rohan-0448/privchat/actions/workflows/tests.yml/badge.svg)](https://github.com/rohan-0448/privchat/actions/workflows/tests.yml)

PrivChat detects personally identifiable information (PII), replaces sensitive values with stable placeholders, and sends only the sanitized prompt to a locally hosted Ollama model. It is designed as a transparent privacy layer for local LLM workflows rather than a black-box chatbot.

![Original PrivChat prototype](docs/original-prototype.png)

> The screenshot above is from the recovered original prototype. This repository contains a rebuilt, API-consistent and security-hardened version of the same project.

## Why this project

Users frequently paste names, contact details, identifiers, or payment information into AI interfaces without seeing what leaves the application. PrivChat makes that boundary visible:

```text
Original prompt → PII detection → Placeholder sanitization → Local Ollama model
```

Example:

```text
Rohan can be reached at rohan@example.com from Delhi.
```

becomes:

```text
[PERSON_1] can be reached at [EMAIL_1] from [LOCATION_1].
```

## Highlights

- Hybrid detection using **spaCy NER** plus deterministic rules for emails, phones, PAN, Aadhaar, IP addresses, and Luhn-valid payment cards.
- Stable typed placeholders such as `[PERSON_1]` and `[EMAIL_1]`.
- **Local-only inference** through Ollama; no cloud LLM API is required.
- No server-side chat history or persistence of original prompts.
- Async FastAPI-to-Ollama communication with graceful offline handling.
- Responsive browser UI with a transparent PII inspection panel.
- Unit tests, API tests, a small synthetic evaluation harness, and GitHub Actions CI.

## Technology stack

- **Backend:** Python, FastAPI, Pydantic, HTTPX
- **NLP:** spaCy `en_core_web_sm` + validated regex rules
- **LLM runtime:** Ollama
- **Frontend:** HTML, CSS, vanilla JavaScript
- **Testing:** pytest, FastAPI TestClient

## Architecture

```mermaid
flowchart LR
    A[Browser prompt] --> B[FastAPI]
    B --> C[Regex validators]
    B --> D[spaCy NER]
    C --> E[Overlap resolution]
    D --> E
    E --> F[Stable placeholders]
    F --> G[Sanitized prompt]
    G --> H[Local Ollama model]
    H --> I[Response + inspection metadata]
```

More detail is available in [docs/architecture.md](docs/architecture.md).

## Local setup

### Prerequisites

- Python 3.11 or newer
- [Ollama](https://ollama.com/) running locally

### 1. Create an environment

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
python -m pip install -r requirements-dev.txt
python -m spacy download en_core_web_sm
```

### 3. Pull a local model

```bash
ollama pull llama3.2:1b
```

### 4. Run PrivChat

```bash
uvicorn backend.app.main:app --reload
```

Open `http://localhost:8000`.

The interactive API documentation is available at `http://localhost:8000/docs`.

## Configuration

Copy the example environment file when you need custom values:

```bash
cp .env.example .env
```

The application reads these variables from the process environment:

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama API |
| `OLLAMA_MODEL` | `llama3.2:1b` | Default generation model |
| `OLLAMA_TIMEOUT_SECONDS` | `60` | Model request timeout |
| `SPACY_MODEL` | `en_core_web_sm` | Contextual NER pipeline |
| `MAX_MESSAGE_LENGTH` | `10000` | API input limit |
| `ALLOWED_ORIGINS` | localhost origins | Optional CORS allowlist |

## API example

```bash
curl -X POST http://localhost:8000/api/process \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Email Rohan at rohan@example.com about the Delhi meeting.",
    "model": "llama3.2:1b"
  }'
```

Response shape:

```json
{
  "sanitized_message": "Email [PERSON_1] at [EMAIL_1] about the [LOCATION_1] meeting.",
  "detected_entities": [
    {
      "text": "rohan@example.com",
      "label": "EMAIL",
      "start": 15,
      "end": 32,
      "placeholder": "[EMAIL_1]",
      "source": "regex"
    }
  ],
  "pii_detected": true,
  "llm_response": "...",
  "llm_status": "generated",
  "model_used": "llama3.2:1b",
  "usage": {
    "total_duration_ms": 742.1,
    "prompt_tokens": 31,
    "response_tokens": 55
  }
}
```

## Tests and evaluation

```bash
pytest
python -m evaluation.evaluate
```

The bundled evaluation cases are a deterministic smoke test, not evidence of production accuracy. A credible resume metric should come from a larger manually labelled dataset and should report precision, recall, and F1 by entity type.

## Privacy decisions

- The backend does not store conversations or original prompts.
- Only the sanitized message is sent to the Ollama generation endpoint.
- The browser displays detected values locally so users can inspect what was removed.
- The application does not fabricate confidence scores for spaCy entities.
- If the spaCy model is unavailable, structured regex detection still works and health status clearly reports regex-only mode.

## Project status

The recovered prototype has been converted into a runnable portfolio repository. The full audit and remaining roadmap are documented in [PROJECT_AUDIT.md](PROJECT_AUDIT.md).

## Resume-ready description

> Built a privacy-aware local LLM interface using Python, FastAPI, spaCy, and Ollama that detects and masks structured and contextual PII before inference; implemented stable placeholder sanitization, async model communication, client-side inspection, and automated API/detection tests.
