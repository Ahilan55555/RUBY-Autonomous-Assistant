import json
import re
import requests

OLLAMA_URL = (
    "http://localhost:11434/api/generate"
)

from configs.settings import OLLAMA_NUM_CTX, OLLAMA_CLASSIFIER_MODEL


VALID_LABELS = {"CHAT", "COMMAND", "MIXED"}


# A MIXED request may contain a post-action explanation or summary, but a
# follow-up computer operation must never be sent to ChatAgent as conversation.
_OPERATIONAL_ACTION = (
    r"open|launch|start|search|find|look\s+up|look\s+for|"
    r"click|double[- ]click|right[- ]click|scroll|play|watch|"
    r"navigate|visit|go\s+to|type|enter|download|upload|"
    r"run|execute|create|delete|install|close|switch\s+to"
)
_MIXED_CHAT_ACTION_RE = re.compile(
    rf"^\s*(?:(?:and|then|after\s+that)\s+)?(?:please\s+)?(?:{_OPERATIONAL_ACTION})\b"
    rf"|\b(?:and|then|after\s+that|followed\s+by)\s+(?:please\s+)?(?:{_OPERATIONAL_ACTION})\b",
    re.IGNORECASE,
)


def mixed_chat_contains_environment_action(chat_text):
    """Return True when a MIXED chat fragment still asks Ruby to act on a UI.

    This is a routing guard, not a general intent classifier. It deliberately
    checks imperative action positions (the start of the fragment or after an
    action connector) so explanatory phrases such as "why open-source projects
    matter" are not mistaken for executable instructions.
    """
    if not isinstance(chat_text, str) or not chat_text.strip():
        return False
    return bool(_MIXED_CHAT_ACTION_RE.search(chat_text))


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
        "stream": False,
        "prompt": f"""
You are Ruby's request router. Classify the USER REQUEST into exactly one label.
Return only CHAT, COMMAND, or MIXED, with no explanation or punctuation.

Classify by WHAT RUBY MUST DO to satisfy the request, not by grammar alone.
The words "tell me", "give me", "show me", or a question mark do not by
themselves mean that a computer action is required.

CHAT:
The user wants information, an explanation, a calculation, creative text,
ordinary conversation, or a memory operation that ChatAgent can handle from
the conversation or general model knowledge. No external computer state or
external lookup is required.

COMMAND:
The user asks Ruby to interact with, inspect, or retrieve information from the
computer or an external service. This includes opening applications or sites,
searching the web, reading/listing files, running programs, observing the current
screen, or checking the current state of the device. A question about the live
computer environment is still COMMAND.
A sequence of computer operations is still one COMMAND, even when the user
connects the operations with "and", "then", commas, or other sequencing words.
Do not classify a task as MIXED merely because it contains multiple actions.

MIXED:
The user asks for at least one computer/external action AND a separate answer,
explanation, analysis, or summary based on the action or its results.

CHAT examples:
hello -> CHAT
What is robotics? -> CHAT
Explain how a transistor works -> CHAT
Tell me the formula for Einstein's mass-energy equation -> CHAT
Give me 100 random words -> CHAT
What is 2 + 2? -> CHAT
What is Firefox? -> CHAT

COMMAND examples:
Open Firefox -> COMMAND
Search Google for robotics -> COMMAND
Search Google for "what is robotics?" -> COMMAND
Create a folder named robotics -> COMMAND
Read ~/ruby/README.md -> COMMAND
List the files in the current directory -> COMMAND
Open YouTube, search for math, and play the third video -> COMMAND
Search Google, open the first result, and scroll down -> COMMAND
What is open on my screen? -> COMMAND
Observe my screen and describe the visible state -> COMMAND

MIXED examples:
Open Firefox and explain what Firefox is -> MIXED
Search Google for robotics and summarize the results -> MIXED
Open the project folder and tell me what files are inside -> MIXED
Open YouTube and tell me which video titles are visible -> MIXED
Open YouTube, inspect the current page, and report the videos shown -> MIXED

IMPORTANT DISTINCTIONS:
- "What is Firefox?" asks for general knowledge: CHAT.
- "What is open in Firefox right now?" asks for live application state: COMMAND.
- "What is currently on my screen?" requires screen observation: COMMAND.
- "Open YouTube and tell me what videos are visible" requires an action and
  a separate report grounded in the resulting observation: MIXED.
- Do not infer that an action is needed merely because a browser or application
  happens to be open. Current context is not itself a user instruction.
- Do not classify a search as CHAT merely because its search phrase is a question.
- Do not classify a knowledge question as COMMAND merely because it begins with
  "tell me", "give me", "what is", or "show me".

USER REQUEST:
{text}

LABEL:
""",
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
The command part must preserve EVERY computer operation requested by the user,
including later operations after "and", "then", or commas.
Never move an executable computer operation (for example open, search, click,
scroll, play, watch, type, navigate, or download) into the chat part.
The chat part may request a summary, explanation, description, or report based on
the evidence collected after the command has completed.
The chat part must be a standalone request that can be answered after the action.
Return JSON only, matching the supplied schema.

Examples:
Input: Open Firefox and explain what Firefox is.
{{"command":"Open Firefox","chat":"Explain what Firefox is."}}

Input: Search Google for robotics and summarize the results.
{{"command":"Search Google for robotics","chat":"Summarize the search results."}}

Input: Open the project folder and tell me what files are inside.
{{"command":"Open the project folder","chat":"Tell me what files are inside."}}

Input: Open YouTube and tell me which video titles are visible.
{{"command":"Open YouTube and inspect the currently visible page","chat":"Report the video titles visible on the page."}}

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
