import sys
import json
import time
import requests
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.bootstrap import initialize_runtime
from core.capability_registry_v2 import planner_capabilities
from modules.agents.llm_planner import LLMPlanner
from modules.llm.ollama_client import SYSTEM_PROMPT, OLLAMA_URL


def main():
    initialize_runtime()

    capabilities = planner_capabilities()
    assert len(capabilities) == 21

    goal = "List the files in the current directory"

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

    # Reproduce the exact application-level production prompt.
    combined_prompt = f"{SYSTEM_PROMPT}\n\nUser: {planner_prompt}"

    payload = {
        "model": "qwen2.5:7b",
        "keep_alive": "30m",
        "prompt": combined_prompt,
        "stream": False,
        "options": {
            "num_ctx": 8192
        }
    }

    print("========== 8192 CONTEXT EXPERIMENT ==========")
    print("Capabilities:", len(capabilities))
    print("Combined prompt characters:", len(combined_prompt))
    print("Requested context:", 8192)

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
        "response_time_seconds": round(elapsed, 3)
    }

    results = ROOT / "experiments/llm_evaluation/results"
    results.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    output = {
        "test_id": "LLM-004B",
        "context_requested": 8192,
        "goal": goal,
        "combined_prompt_characters": len(combined_prompt),
        "metrics": metrics,
        "raw_response": data.get("response")
    }

    output_file = results / f"context_8192_{run_id}.json"
    output_file.write_text(
        json.dumps(output, indent=4),
        encoding="utf-8"
    )

    print("\n========== TOKEN METRICS ==========")
    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\n========== RAW RESPONSE ==========")
    print(data.get("response"))

    print("\nSaved:", output_file)


if __name__ == "__main__":
    main()