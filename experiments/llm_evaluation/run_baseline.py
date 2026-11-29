import json
import sys
from datetime import datetime
from pathlib import Path

# Add Ruby project root to Python import path.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from configs.settings import OLLAMA_NUM_CTX

from core.bootstrap import initialize_runtime
from core.capability_registry_v2 import planner_capabilities

from modules.agents.llm_planner import LLMPlanner
from modules.llm.ollama_client import ask_llm, SYSTEM_PROMPT

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"


def main():

    print("\n========== RUBY LLM BASELINE EVALUATION ==========")

    # --------------------------------------------------
    # Initialize actual Ruby capability registry.
    # --------------------------------------------------

    print("\n[1] Initializing Ruby runtime")

    initialize_runtime()

    capabilities = planner_capabilities()

    if len(capabilities) != 21:
        raise RuntimeError(
            f"Expected 21 capabilities, found {len(capabilities)}"
        )

    print("Registered capabilities:", len(capabilities))

    # --------------------------------------------------
    # Define test request.
    # --------------------------------------------------

    goal = "Search robotics on YouTube"

    context = {
        "active_app": "firefox",
        "current_website": "youtube"
    }

    # --------------------------------------------------
    # Construct actual Ruby planner prompt.
    # --------------------------------------------------

    print("\n[2] Building actual Ruby planner prompt")

    planner = LLMPlanner()

    planner_prompt = planner._build_prompt(
        goal=goal,
        context=context,
        runtime_capabilities=capabilities
    )

    # This reconstructs the exact prompt string ask_llm sends.
    combined_prompt = (
        f"{SYSTEM_PROMPT}\n\nUser: {planner_prompt}"
    )

    print("Planner prompt:", len(planner_prompt))
    print("Combined prompt:", len(combined_prompt))

    # --------------------------------------------------
    # Direct LLM call.
    #
    # No planner corrections.
    # No semantic validation.
    # No task conversion.
    # No capability execution.
    # --------------------------------------------------

    print("\n[3] Sending request directly to Qwen")

    response = ask_llm(planner_prompt)

    # --------------------------------------------------
    # Save raw experiment.
    # --------------------------------------------------

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    run_id = f"baseline_{timestamp}"

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    prompt_path = RESULTS_DIR / f"{run_id}_prompt.txt"
    response_path = RESULTS_DIR / f"{run_id}_response.txt"
    metadata_path = RESULTS_DIR / f"{run_id}_metadata.json"

    prompt_path.write_text(
        combined_prompt,
        encoding="utf-8"
    )

    response_path.write_text(
        response,
        encoding="utf-8"
    )

    metadata = {
        "run_id": run_id,
        "timestamp": timestamp,
        "model": "qwen2.5:7b",
        "temperature": "Ollama default",
        "capability_count": len(capabilities),
        "goal": goal,
        "context": context,
        "planner_prompt_characters": len(planner_prompt),
        "combined_prompt_characters": len(combined_prompt),
        "raw_response_characters": len(response),
        "postprocessing_applied": False,
        "execution_performed": False,
        "prompt_file": str(prompt_path),
        "response_file": str(response_path),
        "num_ctx": OLLAMA_NUM_CTX,
    }

    metadata_path.write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    print("\n========== RAW LLM RESPONSE ==========")
    print(response)

    print("\n========== EXPERIMENT SAVED ==========")
    print("Prompt:", prompt_path)
    print("Response:", response_path)
    print("Metadata:", metadata_path)

    print("\nBaseline experiment completed.")


if __name__ == "__main__":
    main()
