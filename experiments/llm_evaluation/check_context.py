import sys
import json
import time
import requests
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from core.bootstrap import initialize_runtime
from core.capability_registry_v2 import planner_capabilities
from modules.agents.llm_planner import LLMPlanner
from modules.llm.ollama_client import SYSTEM_PROMPT, OLLAMA_URL

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"


def main():
    print("========== CONTEXT DIAGNOSTIC ==========")

    initialize_runtime()

    capabilities = planner_capabilities()

    assert len(capabilities) == 21

    goal = "Search robotics on YouTube"

    context = {
        "active_app": "firefox",
        "current_website": "youtube"
    }

    planner = LLMPlanner()

    planner_prompt = planner._build_prompt(
        goal=goal,
        context=context,
        runtime_capabilities=capabilities
    )

    combined_prompt = (
        f"{SYSTEM_PROMPT}\n\nUser: {planner_prompt}"
    )

    payload = {
        "model": "qwen2.5:7b",
        "keep_alive": "30m",
        "prompt": planner_prompt,
        "stream": False
    }

    print("Combined prompt characters:", len(combined_prompt))
    print("Runtime context shown by ollama ps: 4096")

    print("\nSending unchanged baseline request...")

    start = time.perf_counter()

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300
    )

    response.raise_for_status()
    data = response.json()

    elapsed = time.perf_counter() - start

    metrics = {
        "model": data.get("model"),
        "prompt_eval_count": data.get("prompt_eval_count"),
        "eval_count": data.get("eval_count"),
        "prompt_eval_duration": data.get("prompt_eval_duration"),
        "eval_duration": data.get("eval_duration"),
        "total_duration": data.get("total_duration"),
        "load_duration": data.get("load_duration"),
        "response_time_seconds": round(elapsed, 3),
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output_file = RESULTS_DIR / f"context_check_{timestamp}.json"

    output_file.write_text(
        json.dumps({
            "goal": goal,
            "combined_prompt_characters": len(combined_prompt),
            "metrics": metrics,
            "raw_response": data.get("response")
        }, indent=4),
        encoding="utf-8"
    )

    print("\n========== OLLAMA TOKEN METRICS ==========")

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\n========== RAW RESPONSE ==========")
    print(data.get("response"))

    print("\nSaved:", output_file)


if __name__ == "__main__":
    main()
