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
    print("========== CONTROLLED CONTEXT COMPARISON ==========")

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

    # Exactly reconstruct the production ask_llm prompt.
    full_prompt = f"{SYSTEM_PROMPT}\n\nUser: {planner_prompt}"

    print("Capabilities:", len(capabilities))
    print("Prompt characters:", len(full_prompt))

    results = []

    for context_size in (4096, 8192):

        print(f"\n========== CONTEXT {context_size} ==========")

        payload = {
            "model": "qwen2.5:7b",
            "keep_alive": "30m",
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "num_ctx": context_size,
                "temperature": 0,
                "seed": 42
            }
        }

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
            "requested_context": context_size,
            "prompt_eval_count": data.get("prompt_eval_count"),
            "eval_count": data.get("eval_count"),
            "prompt_eval_duration": data.get("prompt_eval_duration"),
            "eval_duration": data.get("eval_duration"),
            "total_duration": data.get("total_duration"),
            "load_duration": data.get("load_duration"),
            "response_time_seconds": round(elapsed, 3),
            "raw_response": data.get("response")
        }

        results.append(metrics)

        print("Prompt tokens:", metrics["prompt_eval_count"])
        print("Generated tokens:", metrics["eval_count"])
        print("Response time:", metrics["response_time_seconds"])
        print("\nRAW RESPONSE:")
        print(metrics["raw_response"])

    # Save both trials together.
    output_dir = ROOT / "experiments/llm_evaluation/results"
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output = {
        "experiment": "LLM-005",
        "model": "qwen2.5:7b",
        "temperature": 0,
        "seed": 42,
        "goal": goal,
        "capability_count": len(capabilities),
        "prompt_characters": len(full_prompt),
        "prompt": full_prompt,
        "results": results
    }

    output_file = output_dir / f"context_comparison_{timestamp}.json"

    output_file.write_text(
        json.dumps(output, indent=4),
        encoding="utf-8"
    )

    print("\n========== COMPARISON SAVED ==========")
    print(output_file)


if __name__ == "__main__":
    main()
