const statusElement = document.getElementById("status");
const statusText = document.getElementById("statusText");
const messages = document.getElementById("messages");
const messageInput = document.getElementById("messageInput");
const modelInput = document.getElementById("modelInput");
const sendButton = document.getElementById("sendButton");
const characterCount = document.getElementById("characterCount");
const entityCount = document.getElementById("entityCount");
const emptyState = document.getElementById("emptyState");
const inspectionContent = document.getElementById("inspectionContent");
const sanitizedMessage = document.getElementById("sanitizedMessage");
const entityList = document.getElementById("entityList");

function appendMessage(kind, text) {
  const node = document.createElement("div");
  node.className = `message ${kind}`;
  node.textContent = text;
  messages.appendChild(node);
  messages.scrollTop = messages.scrollHeight;
  return node;
}

function renderInspection(result) {
  const entities = result.detected_entities || [];
  entityCount.textContent = String(entities.length);
  sanitizedMessage.textContent = result.sanitized_message;
  entityList.replaceChildren();

  entities.forEach((entity) => {
    const card = document.createElement("div");
    card.className = "entity-card";

    const details = document.createElement("div");
    const label = document.createElement("div");
    label.className = "entity-label";
    label.textContent = `${entity.label} → ${entity.placeholder}`;
    const value = document.createElement("div");
    value.className = "entity-value";
    value.textContent = entity.text;
    details.append(label, value);

    const meta = document.createElement("div");
    meta.className = "entity-meta";
    meta.textContent = `${entity.source}\n${entity.start}:${entity.end}`;

    card.append(details, meta);
    entityList.appendChild(card);
  });

  emptyState.hidden = true;
  inspectionContent.hidden = false;
}

async function checkHealth() {
  try {
    const response = await fetch("/api/health");
    if (!response.ok) throw new Error("Health request failed");
    const health = await response.json();
    statusElement.className = health.ollama_connected
      ? "status connected"
      : "status disconnected";
    const ner = health.spacy_loaded ? "spaCy ready" : "regex-only mode";
    const model = health.ollama_connected ? "Ollama ready" : "Ollama offline";
    statusText.textContent = `${model} · ${ner}`;
  } catch (_error) {
    statusElement.className = "status disconnected";
    statusText.textContent = "API unavailable";
  }
}

async function submitMessage() {
  const message = messageInput.value.trim();
  const model = modelInput.value.trim();
  if (!message || sendButton.disabled) return;

  appendMessage("user-message", message);
  messageInput.value = "";
  characterCount.textContent = "0 / 10000";
  sendButton.disabled = true;
  sendButton.textContent = "Processing…";
  const loading = appendMessage("system-message", "Detecting and sanitizing locally…");

  try {
    const response = await fetch("/api/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, model: model || null }),
    });

    const result = await response.json();
    if (!response.ok) {
      const detail = typeof result.detail === "string" ? result.detail : "Request failed";
      throw new Error(detail);
    }

    renderInspection(result);
    loading.remove();

    const privacySummary = result.pii_detected
      ? `Removed ${result.detected_entities.length} sensitive entit${result.detected_entities.length === 1 ? "y" : "ies"} before inference.`
      : "No supported PII was detected; the original prompt was sent locally.";
    appendMessage("privacy-message", privacySummary);

    if (result.llm_response) {
      appendMessage("assistant-message", result.llm_response);
    } else {
      appendMessage("error-message", result.warning || "The local model is unavailable.");
    }
  } catch (error) {
    loading.remove();
    appendMessage("error-message", error instanceof Error ? error.message : "Unexpected error");
  } finally {
    sendButton.disabled = false;
    sendButton.textContent = "Sanitize & send";
    messageInput.focus();
  }
}

messageInput.addEventListener("input", () => {
  characterCount.textContent = `${messageInput.value.length} / 10000`;
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    submitMessage();
  }
});

sendButton.addEventListener("click", submitMessage);
checkHealth();
