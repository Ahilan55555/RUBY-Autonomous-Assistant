import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
import requests

# --------------------------------------------------
# Project setup
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))
from configs.settings import OLLAMA_NUM_CTX

from core.bootstrap import initialize_runtime
from core.capability_registry_v2 import planner_capabilities
from modules.agents.llm_planner import LLMPlanner
from modules.llm.ollama_client import SYSTEM_PROMPT, OLLAMA_URL

BASE_DIR = Path(__file__).resolve().parent
TEST_CASES_FILE = BASE_DIR / "test_cases.json"
RESULTS_DIR = BASE_DIR / "results"

MODEL = "qwen2.5:7b"
NUM_CTX = OLLAMA_NUM_CTX
TEMPERATURE = 0
SEED = 42

CONTEXT = {
    "active_app": "firefox",
    "current_website": "youtube",
}


# --------------------------------------------------
# Evaluation
# --------------------------------------------------
def evaluate_sequence_response(raw_response, test):
    result = {
        "json_valid": False,
        "schema_valid": False,
        "capability_selection": "FAIL",
        "sequence_correct": False,
        "query_correct": False,
        "actual_actions": [],
        "actual_queries": [],
        "status": None,
        "overall": "FAIL",
    }

    try:
        parsed = json.loads(raw_response)
    except (json.JSONDecodeError, TypeError):
        result["reason"] = "Response is not strict JSON."
        return result

    result["json_valid"] = True

    if not isinstance(parsed, dict):
        result["reason"] = "Top-level JSON is not an object."
        return result

    result["status"] = parsed.get("status")
    tasks = parsed.get("tasks")

    if not isinstance(tasks, list):
        result["reason"] = "Missing or invalid tasks list."
        return result

    expected_sequence = test["expected_sequence"]
    expected_count = len(expected_sequence)

    actual_actions = []
    actual_queries = []
    task_shapes_valid = True

    for task in tasks:
        if not isinstance(task, dict):
            task_shapes_valid = False
            actual_actions.append(None)
            actual_queries.append("")
            continue

        intent = task.get("intent")
        target = task.get("target")
        query = task.get("query", "")

        if (
            not isinstance(intent, str)
            or not isinstance(target, str)
            or not intent.strip()
            or not target.strip()
        ):
            task_shapes_valid = False
            actual_actions.append(None)
        else:
            actual_actions.append([intent.strip(), target.strip()])

        actual_queries.append("" if query is None else str(query).strip())

    result["actual_actions"] = actual_actions
    result["actual_queries"] = actual_queries

    result["schema_valid"] = (
        parsed.get("status") == "plan"
        and len(tasks) == expected_count
        and task_shapes_valid
    )

    # Check capability selection AND ordering.
    sequence_correct = len(actual_actions) == expected_count

    if sequence_correct:
        for index, expected in enumerate(expected_sequence):
            accepted_actions = expected["accepted_actions"]

            if actual_actions[index] not in accepted_actions:
                sequence_correct = False
                break

    result["sequence_correct"] = sequence_correct

    result["capability_selection"] = "PASS" if sequence_correct else "FAIL"

    # Check arguments for every task.
    query_correct = len(actual_queries) == expected_count

    if query_correct:
        for index, expected in enumerate(expected_sequence):
            expected_query = expected.get("query")
            actual_query = actual_queries[index]

            if expected_query is None:
                if actual_query:
                    query_correct = False
                    break
            elif actual_query != expected_query:
                query_correct = False
                break

    result["query_correct"] = query_correct

    if sequence_correct and query_correct and result["schema_valid"]:
        result["overall"] = "PASS"

    elif sequence_correct:
        result["overall"] = "PARTIAL"

    else:
        result["overall"] = "FAIL"

    return result


def evaluate_status_response(raw_response, test):
    result = {
        "json_valid": False,
        "schema_valid": False,
        "capability_selection": "N/A",
        "query_correct": None,
        "actual_actions": [],
        "actual_queries": [],
        "status": None,
        "status_correct": False,
        "overall": "FAIL",
    }

    try:
        parsed = json.loads(raw_response)
    except (json.JSONDecodeError, TypeError):
        result["reason"] = "Response is not strict JSON."
        return result

    result["json_valid"] = True

    if not isinstance(parsed, dict):
        result["reason"] = "Response is not a JSON object."
        return result

    expected_status = test["expected_status"]
    actual_status = parsed.get("status")

    result["status"] = actual_status
    result["status_correct"] = actual_status == expected_status

    required_fields = {
        "clarification": ["question", "resolution"],
        "unsupported": ["message"],
        "conversation": ["response"],
    }

    fields = required_fields.get(expected_status, [])

    content_valid = all(
        isinstance(parsed.get(field), str) and parsed[field].strip() for field in fields
    )

    no_executable_tasks = not parsed.get("tasks")

    result["schema_valid"] = (
        result["status_correct"] and content_valid and no_executable_tasks
    )

    if result["schema_valid"]:
        result["overall"] = "PASS"
    elif result["status_correct"]:
        result["overall"] = "PARTIAL"

    result["actual_response"] = parsed

    return result


def evaluate_response(raw_response, test):
    if "expected_status" in test:
        return evaluate_status_response(raw_response, test)
    if "expected_sequence" in test:
        return evaluate_sequence_response(raw_response, test)
    result = {
        "json_valid": False,
        "schema_valid": False,
        "capability_selection": "FAIL",
        "query_correct": False,
        "actual_actions": [],
        "actual_queries": [],
        "status": None,
        "overall": "FAIL",
    }

    try:
        parsed = json.loads(raw_response)
    except (json.JSONDecodeError, TypeError):
        result["overall"] = "FAIL"
        result["reason"] = "Response is not strict JSON."
        return result

    result["json_valid"] = True

    if not isinstance(parsed, dict):
        result["reason"] = "Top-level JSON value is not an object."
        return result

    result["status"] = parsed.get("status")
    tasks = parsed.get("tasks")

    if not isinstance(tasks, list):
        result["reason"] = "Missing or invalid tasks list."
        return result

    actual_actions = []
    actual_queries = []

    for task in tasks:
        if not isinstance(task, dict):
            continue

        intent = task.get("intent")
        target = task.get("target")

        if intent and target:
            actual_actions.append([intent, target])

        actual_queries.append(str(task.get("query", "")).strip())

    result["actual_actions"] = actual_actions
    result["actual_queries"] = actual_queries

    # Batch 1 contains individual capability-selection tests.
    result["schema_valid"] = (
        parsed.get("status") == "plan" and len(tasks) == 1 and len(actual_actions) == 1
    )

    # expected_actions contains acceptable alternatives
    # for a single-action test.
    expected_actions = test.get("expected_actions", [])

    capability_pass = len(actual_actions) == 1 and actual_actions[0] in expected_actions

    result["capability_selection"] = "PASS" if capability_pass else "FAIL"

    # Validate query arguments.
    if "expected_query" in test:
        expected_query = test["expected_query"]
        actual_query = actual_queries[0] if actual_queries else ""
        query_pass = actual_query == expected_query

    elif test.get("query_required") is False:
        query_pass = True

    else:
        actual_query = actual_queries[0] if actual_queries else ""
        query_pass = bool(actual_query)

    result["query_correct"] = query_pass

    if capability_pass and query_pass and result["schema_valid"]:
        result["overall"] = "PASS"
    elif capability_pass:
        result["overall"] = "PARTIAL"
    else:
        result["overall"] = "FAIL"

    return result


# --------------------------------------------------
# Logging
# --------------------------------------------------


def append_results_log(run_id, batch_number, results, run_dir):
    log_file = BASE_DIR / "test_results.md"

    with log_file.open("a", encoding="utf-8") as f:
        f.write(f"\n\n# Batch {batch_number} — Run {run_id}\n")

        for item in results:
            test = item["test"]
            evaluation = item.get("evaluation", {})

            f.write(f"\n## {test['id']} — {test['goal']}\n")

            expected = test.get(
                "expected_sequence",
                test.get("expected_actions", []),
            )

            f.write(f"- Expected actions/sequence: `{expected}`\n")
            f.write(f"- Actual actions: " f"`{evaluation.get('actual_actions', [])}`\n")
            f.write(
                f"- Capability selection: "
                f"{evaluation.get('capability_selection', 'ERROR')}\n"
            )
            f.write(f"- Strict JSON: " f"{evaluation.get('json_valid', False)}\n")
            f.write(f"- Schema valid: " f"{evaluation.get('schema_valid', False)}\n")
            f.write(f"- Query correct: " f"{evaluation.get('query_correct', False)}\n")
            f.write(f"- Latency: " f"{item.get('latency_seconds', 'N/A')} seconds\n")
            f.write(f"- Prompt tokens: " f"{item.get('prompt_eval_count', 'N/A')}\n")
            f.write(f"- Output tokens: " f"{item.get('eval_count', 'N/A')}\n")
            f.write(f"- Result: " f"**{evaluation.get('overall', 'ERROR')}**\n")
            f.write(f"- Raw response: " f"`{run_dir.name}/{test['id']}.response.txt`\n")


# --------------------------------------------------
# Main batch runner
# --------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, default=1)
    args = parser.parse_args()

    batch_key = str(args.batch)

    if not TEST_CASES_FILE.exists():
        raise FileNotFoundError(TEST_CASES_FILE)

    dataset = json.loads(TEST_CASES_FILE.read_text(encoding="utf-8"))

    if batch_key not in dataset["batches"]:
        raise ValueError(f"Batch {batch_key} does not exist.")

    tests = dataset["batches"][batch_key]["tests"]

    if not tests:
        raise ValueError(f"Batch {batch_key} contains no tests.")

    # Initialize Ruby's runtime registry once.
    print("Initializing Ruby runtime...")
    initialize_runtime()

    capabilities = planner_capabilities()
    planner = LLMPlanner()

    print(f"Registered planner capabilities: {len(capabilities)}")
    print(f"Batch {batch_key}: {len(tests)} tests")
    print(f"Model: {MODEL} | Context: {NUM_CTX}")
    print("Execution of generated actions: DISABLED")

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = RESULTS_DIR / f"batch_{batch_key}" / f"run_{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    results = []

    for index, test in enumerate(tests, start=1):
        test_id = test["id"]
        goal = test["goal"]

        print(f"\n[{index}/{len(tests)}] {test_id}: {goal}")

        item = {
            "test": test,
            "latency_seconds": None,
            "prompt_eval_count": None,
            "eval_count": None,
        }

        try:
            # Use Ruby's real planner prompt.
            planner_prompt = planner._build_prompt(
                goal,
                CONTEXT,
                capabilities,
            )

            # Reproduce the full application-level prompt.
            full_prompt = f"{SYSTEM_PROMPT}\n\nUser: {planner_prompt}"

            (run_dir / f"{test_id}.prompt.txt").write_text(
                full_prompt,
                encoding="utf-8",
            )

            payload = {
                "model": MODEL,
                "keep_alive": "30m",
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "num_ctx": NUM_CTX,
                    "temperature": TEMPERATURE,
                    "seed": SEED,
                },
            }

            start_time = time.perf_counter()

            response = requests.post(
                OLLAMA_URL,
                json=payload,
                timeout=300,
            )

            latency = time.perf_counter() - start_time
            response.raise_for_status()

            envelope = response.json()
            raw_model_response = envelope.get("response", "")

            # Preserve the raw model response and Ollama envelope.
            (run_dir / f"{test_id}.response.txt").write_text(
                raw_model_response,
                encoding="utf-8",
            )

            (run_dir / f"{test_id}.ollama.json").write_text(
                json.dumps(envelope, indent=2),
                encoding="utf-8",
            )

            evaluation = evaluate_response(
                raw_model_response,
                test,
            )

            item.update(
                {
                    "latency_seconds": round(latency, 3),
                    "prompt_eval_count": envelope.get("prompt_eval_count"),
                    "eval_count": envelope.get("eval_count"),
                    "evaluation": evaluation,
                }
            )

            metadata = {
                "test_id": test_id,
                "goal": goal,
                "model": MODEL,
                "num_ctx": NUM_CTX,
                "temperature": TEMPERATURE,
                "seed": SEED,
                "prompt_characters": len(full_prompt),
                "prompt_eval_count": envelope.get("prompt_eval_count"),
                "eval_count": envelope.get("eval_count"),
                "latency_seconds": round(latency, 3),
                "evaluation": evaluation,
            }

            print(
                f"  Result: {evaluation['overall']} | "
                f"Action: {evaluation['actual_actions']} | "
                f"Latency: {latency:.2f}s"
            )

        except Exception as exc:
            item["error"] = repr(exc)
            item["evaluation"] = {
                "overall": "ERROR",
                "reason": repr(exc),
            }

            (run_dir / f"{test_id}.error.txt").write_text(
                repr(exc),
                encoding="utf-8",
            )

            metadata = {
                "test_id": test_id,
                "goal": goal,
                "error": repr(exc),
                "evaluation": item["evaluation"],
            }

            print(f"  ERROR: {exc}")

        (run_dir / f"{test_id}.metadata.json").write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8",
        )

        results.append(item)

    # Batch summary.
    counts = {
        "PASS": 0,
        "PARTIAL": 0,
        "FAIL": 0,
        "ERROR": 0,
    }

    for item in results:
        outcome = item.get("evaluation", {}).get("overall", "ERROR")
        counts[outcome] = counts.get(outcome, 0) + 1

    summary = {
        "run_id": run_id,
        "batch": batch_key,
        "model": MODEL,
        "num_ctx": NUM_CTX,
        "temperature": TEMPERATURE,
        "seed": SEED,
        "total_tests": len(results),
        "results": counts,
    }

    (run_dir / "summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    append_results_log(
        run_id,
        batch_key,
        results,
        run_dir,
    )

    print("\n========== BATCH SUMMARY ==========")
    print(json.dumps(summary, indent=2))
    print(f"\nRaw results saved in: {run_dir}")
    print(f"Evaluation log updated: {BASE_DIR / 'test_results.md'}")


if __name__ == "__main__":
    main()
