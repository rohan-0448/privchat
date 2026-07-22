# Project audit

## What the recovered archive contained

- A FastAPI backend implementing spaCy-based entity detection and Ollama inference.
- A polished single-page HTML prototype.
- Two screenshots showing the interface and locally installed Ollama models.
- A complete Windows virtual environment (`test/`) with more than 9,000 generated files.

## Critical issues found

1. **The UI and API did not match.** The frontend called `/send_request` and `/get_response/{id}`, while the backend exposed only `/process_message`.
2. **The archive was not repository-ready.** The bundled virtual environment accounted for almost all of the 291 MB extracted size.
3. **Confidence values were fabricated.** The backend generated confidence scores from `hash()` and the frontend used random fallback values. These were removed.
4. **Important structured PII was missing.** spaCy's general NER model does not reliably detect email addresses, phone numbers, payment cards, PAN, Aadhaar, or IP addresses. The rebuilt detector combines regex validation with spaCy.
5. **Sensitive prompts were stored in an unbounded in-memory dictionary.** The rebuilt version stores no server-side chat history.
6. **The async endpoint used blocking HTTP requests.** The rebuilt version uses an asynchronous HTTP client.
7. **The UI inserted untrusted user/model strings through `innerHTML`.** The rebuilt UI renders untrusted values through `textContent` to reduce script-injection risk.
8. **CORS allowed every origin while credentials were enabled.** The rebuilt version uses same-origin serving and a restricted configurable allowlist.
9. **No dependency manifest, tests, evaluation harness, environment template, or architecture documentation existed.** These are now included.
10. **The previously mentioned 83% detection metric cannot be verified from this archive.** No dataset, evaluation script, or experiment output supporting that number was present.

## Current repository status

The repository is now suitable for a public portfolio as a functional local-first prototype:

- [x] Consistent API and frontend
- [x] Local Ollama integration
- [x] Hybrid spaCy + regex PII detection
- [x] Stable typed placeholders
- [x] No server-side conversation storage
- [x] Responsive frontend
- [x] Unit/API tests
- [x] Synthetic evaluation smoke test
- [x] Setup documentation
- [x] Architecture documentation
- [x] GitHub Actions test workflow

## Valuable next improvements

- [ ] Build a larger manually labelled evaluation set covering ambiguous real-world prompts.
- [ ] Report precision, recall, and F1 by entity type instead of a generic accuracy number.
- [ ] Add configurable privacy policies so users can choose which entity types are masked.
- [ ] Add optional reversible local vaulting when a workflow genuinely needs to restore placeholders.
- [ ] Add streaming model responses without exposing the original PII.
- [ ] Add browser-level end-to-end tests.
- [ ] Package the application with Docker Compose for one-command startup.
