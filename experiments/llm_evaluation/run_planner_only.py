import json
import sys
import time
from datetime import datetime
from pathlib import Path
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from configs.settings import OLLAMA_NUM_CTX

from core.bootstrap import initialize_runtime
from core.capability_registry_v2 import planner_capabilities
from modules.agents.llm_planner import LLMPlanner
from modules.llm.ollama_client import OLLAMA_URL


BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"


def main():
    goal = "List the files in the current directory"

    context = {
        "active_app": "firefox",
        "current_website": "youtube"
    }

    print("========== EXPERIMENT B: PLANNER ONLY ==========")

    initialize_runtime()
    capabilities = planner_capabilities()

    assert len(capabilities) == 21, (
        f"Expected 21 capabilities, found {len(capabilities)}"
    )

    planner = LLMPlanner()

    planner_prompt = planner._build_prompt(
        goal=goal,
        context=context,
        runtime_capabilities=capabilities
    )

    # Deliberately exclude the legacy SYSTEM_PROMPT.
    # All other Ollama settings remain unchanged.
    payload = {
        "model": "qwen2.5:7b",
        "keep_alive": "30m",
        "prompt": planner_prompt,
        "stream": False,
        "options": {
            "num_ctx": OLLAMA_NUM_CTX,
        }
    }

    print("Capabilities:", len(capabilities))
    print("Prompt characters:", len(planner_prompt))
    print("Legacy system prompt: EXCLUDED")

    start = time.perf_counter()

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300
    )

    response.raise_for_status()
    raw_output = response.json()["response"]

    elapsed = time.perf_counter() - start

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id = f"LLM-003B_{timestamp}"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    prompt_file = RESULTS_DIR / f"{run_id}_prompt.txt"
    response_file = RESULTS_DIR / f"{run_id}_response.txt"
    metadata_file = RESULTS_DIR / f"{run_id}_metadata.json"

    prompt_file.write_text(planner_prompt, encoding="utf-8")
    response_file.write_text(raw_output, encoding="utf-8")

    metadata = {
        "test_id": "LLM-003B",
        "condition": "planner_prompt_without_legacy_system_prompt",
        "model": "qwen2.5:7b",
        "goal": goal,
        "context": context,
        "capability_count": len(capabilities),
        "prompt_characters": len(planner_prompt),
        "response_time_seconds": round(elapsed, 3),
        "postprocessing": False,
        "execution": False
    }

    metadata_file.write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    print("\n========== RAW LLM RESPONSE ==========")
    print(raw_output)

    print("\nResponse time:", round(elapsed, 3), "seconds")
    print("Saved response:", response_file)
    print("Saved metadata:", metadata_file)


if __name__ == "__main__":
    main()
