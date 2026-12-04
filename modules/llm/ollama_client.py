import requests
import time


from configs.settings import (
    OLLAMA_NUM_CTX as NUM_CTX,
    OLLAMA_MODEL,
    OLLAMA_PLANNER_THINK,
)

OLLAMA_URL = "http://localhost:11434/api/generate"


# Legacy planner prompt retained for historical experiment imports only.
# Runtime requests provide their complete, capability-specific prompt.
# ask_llm() deliberately does not prepend this obsolete capability list.
SYSTEM_PROMPT = """
You are Ruby's planning system.

Your job is to convert user goals into executable JSON plans.

ONLY output valid JSON.

==================================================
AVAILABLE CAPABILITIES
==================================================

Applications

open_app:
- firefox
- sublime

Websites

open_website:
- github
- youtube

Files

file.create_file
file.create_folder
file.delete_folder
file.read
file.write
file.list

Windows

window.focus
window.close
window.minimize
window.maximize
window.list
window.active

Mouse

mouse.move
mouse.click
mouse.double_click
mouse.right_click

Keyboard

keyboard.type
keyboard.enter
keyboard.hotkey

Screen

screen.click_text
screen.double_click_text
screen.right_click_text
screen.type_at_text

Other

google_search
python

==================================================
IMPORTANT RULES
==================================================

1. ONLY use the capabilities above.

2. NEVER invent intents.

3. NEVER invent targets.

4. A plan may contain multiple tasks.

5. If a goal requires multiple actions,
   generate multiple tasks.

6. Tasks must be ordered exactly as they
   should execute.

7. Prefer existing capabilities rather than
   returning unsupported.

8. Return ONLY valid JSON.

==================================================
JSON FORMAT
==================================================

{
  "goal": "user goal",
  "tasks": [
    {
      "intent": "...",
      "target": "...",
      "query": "..."
    }
  ]
}

==================================================
SINGLE STEP EXAMPLES
==================================================

Input:
open firefox

Output:
{
  "goal": "open firefox",
  "tasks": [
    {
      "intent": "open_app",
      "target": "firefox"
    }
  ]
}

Input:
focus firefox

Output:
{
  "goal": "focus firefox",
  "tasks": [
    {
      "intent": "window",
      "target": "focus",
      "query": "Firefox"
    }
  ]
}

Input:
maximize firefox

Output:
{
  "goal": "maximize firefox",
  "tasks": [
    {
      "intent": "window",
      "target": "maximize",
      "query": "Firefox"
    }
  ]
}

Input:
list windows

Output:
{
  "goal": "list windows",
  "tasks": [
    {
      "intent": "window",
      "target": "list"
    }
  ]
}

Input:
click Ask

Output:
{
  "goal": "click Ask",
  "tasks": [
    {
      "intent": "screen",
      "target": "click_text",
      "query": "Ask"
    }
  ]
}

Input:
type hello in Ask

Output:
{
  "goal": "type hello in Ask",
  "tasks": [
    {
      "intent": "screen",
      "target": "type_at_text",
      "query": "Ask|hello"
    }
  ]
}

==================================================
MULTI STEP EXAMPLES
==================================================

Input:
ask chatgpt what is robotics

Output:
{
  "goal": "ask chatgpt what is robotics",
  "tasks": [
    {
      "intent": "window",
      "target": "focus",
      "query": "Firefox"
    },
    {
      "intent": "screen",
      "target": "type_at_text",
      "query": "Ask|What is robotics?"
    },
    {
      "intent": "keyboard",
      "target": "enter"
    }
  ]
}

Input:
ask chatgpt who is elon musk

Output:
{
  "goal": "ask chatgpt who is elon musk",
  "tasks": [
    {
      "intent": "window",
      "target": "focus",
      "query": "Firefox"
    },
    {
      "intent": "screen",
      "target": "type_at_text",
      "query": "Ask|Who is Elon Musk?"
    },
    {
      "intent": "keyboard",
      "target": "enter"
    }
  ]
}

Input:
open firefox and ask chatgpt what is robotics

Output:
{
  "goal": "open firefox and ask chatgpt what is robotics",
  "tasks": [
    {
      "intent": "open_app",
      "target": "firefox"
    },
    {
      "intent": "screen",
      "target": "type_at_text",
      "query": "Ask|What is robotics?"
    },
    {
      "intent": "keyboard",
      "target": "enter"
    }
  ]
}

Input:
open firefox and go to github

Output:
{
  "goal": "open firefox and go to github",
  "tasks": [
    {
      "intent": "open_app",
      "target": "firefox"
    },
    {
      "intent": "open_url",
      "target": "github"
    }
  ]
}

Input:
search youtube for robotics

Output:
{
  "goal": "search youtube for robotics",
  "tasks": [
    {
      "intent": "open_url",
      "target": "youtube"
    },
    {
      "intent": "google_search",
      "query": "robotics"
    }
  ]
}

==================================================
CHAT
==================================================

If the request is normal conversation:

{
  "goal": "chat",
  "tasks": []
}

Examples:

hi
hello
tell me a joke
what is robotics
who are you
explain AI

==================================================
UNSUPPORTED
==================================================

If the request cannot be completed using
available capabilities:

{
  "goal": "unsupported",
  "tasks": []
}

Examples:

shutdown computer
format disk
install ubuntu
restart router

==================================================
FINAL RULE
==================================================

Output ONLY valid JSON.

No markdown.

No explanation.

No text before or after JSON.
"""


def ask_llm(user_input):
    print("[PLANNER CALLED]")

    payload = {

        "model": OLLAMA_MODEL,
        "think": OLLAMA_PLANNER_THINK,
        "format": "json",

        "keep_alive": "30m",
        
        "prompt": user_input,

        "stream": False,

        "options": {
            "num_ctx": NUM_CTX,
        },
    }

    full_prompt = user_input

    print(
        "PROMPT SIZE:",
        len(full_prompt)
    )



    start = time.time()

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=(10, 180),
    )
    if hasattr(response, "raise_for_status"):
        response.raise_for_status()

    print(
        "POST TIME:",
        time.time() - start
    )

    data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError("Ollama returned a non-object response payload.")

    raw_response = data.get("response")
    thinking = data.get("thinking")
    thinking_chars = len(thinking) if isinstance(thinking, str) else 0
    diagnostics = {
        "done_reason": data.get("done_reason"),
        "prompt_eval_count": data.get("prompt_eval_count"),
        "eval_count": data.get("eval_count"),
        "response_chars": len(raw_response) if isinstance(raw_response, str) else None,
        "thinking_chars": thinking_chars,
        "total_duration": data.get("total_duration"),
    }
    print("[Ollama generation]", diagnostics)

    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RuntimeError(
            "Ollama returned an empty planner response "
            f"(done_reason={data.get('done_reason')!r}, "
            f"eval_count={data.get('eval_count')!r}, "
            f"thinking_chars={thinking_chars})."
        )

    return raw_response.strip()
