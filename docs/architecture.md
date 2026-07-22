# Architecture

## Request flow

```text
Browser
  │
  │ POST /api/process (original prompt over localhost)
  ▼
FastAPI application
  │
  ├─ Regex detector
  │    email, phone, PAN, Aadhaar, IP, Luhn-valid cards
  │
  ├─ spaCy NER
  │    person, location, organization
  │
  ├─ overlap resolution + stable placeholders
  │
  └─ sanitized prompt only
          │
          ▼
      Ollama API
          │
          ▼
   Local model response
```

## Privacy boundary

The original prompt reaches only the browser and the FastAPI process running on the user's machine. PrivChat sends the sanitized prompt to Ollama. The current implementation intentionally avoids server-side conversation persistence.

## Detection strategy

Structured identifiers are better handled with deterministic validators than a general-purpose NER model. PrivChat therefore gives validated regex matches higher overlap priority than spaCy entities. For example, an email address is classified as `EMAIL` even if a contextual model recognizes part of it as another entity.

The application does not expose invented confidence scores. The entity `source` field indicates whether a finding came from a regex rule or spaCy.

## Placeholder strategy

Entities are replaced in reverse character order to preserve offsets. Repeated identical entities reuse the same placeholder within a prompt:

```text
Email a@b.com and copy a@b.com
        ↓
Email [EMAIL_1] and copy [EMAIL_1]
```

## Failure behaviour

If Ollama is unavailable, the API still returns the detected entities and sanitized message with `llm_status: unavailable`. This lets the privacy layer remain independently testable.
