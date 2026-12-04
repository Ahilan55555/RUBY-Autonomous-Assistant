import json
import requests

OLLAMA_URL = (
    "http://localhost:11434/api/generate"
)

from configs.settings import OLLAMA_NUM_CTX, OLLAMA_CLASSIFIER_MODEL


VALID_LABELS = {"CHAT", "COMMAND", "MIXED"}


def _post_ollama(payload):
    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=30,
    )
    if hasattr(response, "raise_for_status"):
        response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or not isinstance(data.get("response"), str):
        raise ValueError("Ollama returned an invalid classifier response.")
    return data["response"]


def classify(text):
    """Return CHAT, COMMAND, or MIXED using the dedicated lightweight model."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("A non-empty user request is required for classification.")

    payload = {
        "model": OLLAMA_CLASSIFIER_MODEL,
        "prompt": f"""
You are Ruby's request router. Classify the USER REQUEST into exactly one label.
Return only the label, with no explanation and no punctuation.

CHAT: The user wants information, an explanation, a conversation, or a memory
operation that ChatAgent can handle. No external desktop/browser/file/terminal
action is requested.
COMMAND: The user asks Ruby to perform one or more actions in the computer
environment. Questions that explicitly request Ruby to search, open, run, create,
read, edit, navigate, click, or otherwise operate are COMMAND even if the action
contains a question as its search text.
MIXED: The user asks for at least one computer action AND a separate answer,
explanation, analysis, or summary from Ruby in the same request.

Examples:
hello -> CHAT
What is robotics? -> CHAT
Explain how a transistor works -> CHAT
Remember that I prefer Python -> CHAT
Search Google for robotics -> COMMAND
Search Google for "what is robotics?" -> COMMAND
Open Firefox -> COMMAND
What is my current working directory? -> COMMAND
Create a folder named robotics -> COMMAND
Open Firefox and explain what Firefox is -> MIXED
Search Google for robotics and summarize the results -> MIXED
Open the project folder and tell me what files are inside -> MIXED

Do not classify a search query as CHAT merely because the query is phrased as a
question. Classify by what the user is asking RUBY to DO.

USER REQUEST:
{text}

LABEL:
""",
        "stream": False,
        "options": {
            "num_ctx": OLLAMA_NUM_CTX,
            "temperature": 0,
            "num_predict": 8,
        },
    }

    raw = _post_ollama(payload).strip().upper()
    label = raw.splitlines()[0].strip().strip("`* .:") if raw else ""
    if label not in VALID_LABELS:
        raise ValueError(f"Classifier returned an invalid label: {raw[:80]!r}")
    return label


def decompose_mixed(text):
    """Split a MIXED request into the action clause and the user-facing question.

    The action text is subsequently passed through Ruby's normal validation and
    planner. This function does not execute anything.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("A non-empty mixed request is required.")

    schema = {
        "type": "object",
        "properties": {
            "command": {"type": "string"},
            "chat": {"type": "string"},
        },
        "required": ["command", "chat"],
        "additionalProperties": False,
    }
    payload = {
        "model": OLLAMA_CLASSIFIER_MODEL,
        "prompt": f"""
Split the user's MIXED request into two concise parts:
- command: ONLY the action Ruby must perform on the computer.
- chat: ONLY the question, explanation, analysis, or summary Ruby must provide.

Preserve the user's original intent. Do not invent actions, targets, facts, or
queries. Do not turn a question that is merely a search phrase into the chat part.
The command part must be executable as a standalone natural-language request.
The chat part must be a standalone request that can be answered after the action.
Return JSON only, matching the supplied schema.

Examples:
Input: Open Firefox and explain what Firefox is.
{{"command":"Open Firefox","chat":"Explain what Firefox is."}}

Input: Search Google for robotics and summarize the results.
{{"command":"Search Google for robotics","chat":"Summarize the search results."}}

Input: Open the project folder and tell me what files are inside.
{{"command":"Open the project folder","chat":"Tell me what files are inside."}}

USER REQUEST:
{text}
""",
        "format": schema,
        "stream": False,
        "options": {
            "num_ctx": OLLAMA_NUM_CTX,
            "temperature": 0,
            "num_predict": 256,
        },
    }

    raw = _post_ollama(payload)
    try:
        parts = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Classifier could not split the mixed request into valid JSON.") from exc

    if not isinstance(parts, dict):
        raise ValueError("Mixed-request decomposition must be a JSON object.")
    command = parts.get("command")
    chat = parts.get("chat")
    if not isinstance(command, str) or not command.strip():
        raise ValueError("Mixed-request decomposition returned an empty command part.")
    if not isinstance(chat, str) or not chat.strip():
        raise ValueError("Mixed-request decomposition returned an empty chat part.")

    return {"command": command.strip(), "chat": chat.strip()}
