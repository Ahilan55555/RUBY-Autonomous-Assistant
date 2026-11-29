import argparse
import json
import re
import sys
import time
import requests
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from configs.settings import OLLAMA_NUM_CTX

from core.bootstrap import initialize_runtime
from core.capability_registry_v2 import planner_capabilities
from modules.agents.llm_planner import LLMPlanner
from modules.llm.ollama_client import SYSTEM_PROMPT, OLLAMA_URL


RESULTS = Path(__file__).resolve().parent / "results"


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--id", required=True)
    parser.add_argument("--goal", required=True)
    parser.add_argument("--num-ctx", type=int, default=OLLAMA_NUM_CTX)

    args = parser.parse_args()

    print("\n========== RUBY LLM EVALUATION ==========")
    print("Test:", args.id)
    print("Goal:", args.goal)
    print("Context:", args.num_ctx)

    initialize_runtime()

    capabilities = planner_capabilities()

    if len(capabilities) != 21:
        raise RuntimeError(
            f"Expected 21 capabilities, found {len(capabilities)}"
        )

    context = {
        "active_app": "firefox",
        "current_website": "youtube"
    }

    planner = LLMPlanner()

    planner_prompt = planner._build_prompt(
        goal=args.goal,
        context=context,
        runtime_capabilities=capabilities
    )

    # Reproduce the complete production prompt.
    full_prompt = f"{SYSTEM_PROMPT}\n\nUser: {planner_prompt}"

    payload = {
        "model": "qwen2.5:7b",
        "keep_alive": "30m",
        "prompt": full_prompt,
        "stream": False,
        "options": {
            "num_ctx": args.num_ctx,
            "temperature": 0,
            "seed": 42
        }
    }

    print("Capabilities:", len(capabilities))
    print("Prompt characters:", len(full_prompt))

    print("\n========== DIRECT OLLAMA REQUEST ==========")

    start = time.perf_counter()

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=300
    )

    response.raise_for_status()

    data = response.json()

    elapsed = time.perf_counter() - start

    raw_output = data.get("response", "")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "_", args.id)
    run_id = f"{safe_id}_{timestamp}"

    RESULTS.mkdir(parents=True, exist_ok=True)

    prompt_file = RESULTS / f"{run_id}_prompt.txt"
    response_file = RESULTS / f"{run_id}_response.txt"
    metadata_file = RESULTS / f"{run_id}_metadata.json"

    prompt_file.write_text(full_prompt, encoding="utf-8")
    response_file.write_text(raw_output, encoding="utf-8")

    metadata = {
        "test_id": args.id,
        "run_id": run_id,
        "model": "qwen2.5:7b",
        "goal": args.goal,
        "context": context,
        "capability_count": len(capabilities),
        "num_ctx": args.num_ctx,
        "temperature": 0,
        "seed": 42,
        "prompt_characters": len(full_prompt),
        "prompt_eval_count": data.get("prompt_eval_count"),
        "eval_count": data.get("eval_count"),
        "response_time_seconds": round(elapsed, 3),
        "postprocessing": False,
        "execution": False
    }

    metadata_file.write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    print("\n========== RAW RESPONSE ==========")
    print(raw_output)

    print("\n========== METRICS ==========")
    print("Prompt tokens:", data.get("prompt_eval_count"))
    print("Generated tokens:", data.get("eval_count"))
    print("Response time:", round(elapsed, 3), "seconds")

    print("\nSaved response:", response_file)
    print("Saved metadata:", metadata_file)


if __name__ == "__main__":
    main()
