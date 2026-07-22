# Publish this repository

Create an empty public repository named `privchat` under `rohan-0448`. Do not initialize it with a README, `.gitignore`, or license.

From the extracted project directory, run:

```bash
git init -b main
git config user.name "Rohan Indora"
git config user.email "YOUR_VERIFIED_GITHUB_EMAIL"
git add .
git status
git commit -m "Build privacy-aware local LLM interface"
git remote add origin git@github.com:rohan-0448/privchat.git
git push -u origin main
```

If the GitHub repository was accidentally initialized with a remote commit:

```bash
git fetch origin main
git push -u origin main --force-with-lease
```

Recommended GitHub description:

> Privacy-aware local LLM interface that detects and masks PII using spaCy and validated rules before sending sanitized prompts to Ollama.

Recommended topics:

```text
privacy llm fastapi spacy ollama pii-detection nlp local-ai python
```
