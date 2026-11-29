import argparse
import contextlib
import io
import json
import sys
from datetime import datetime
from dataclasses import asdict, is_dataclass
from pathlib import Path
from unittest.mock import patch


# --------------------------------------------------
# Project setup
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

BASE_DIR = Path(__file__).resolve().parent

from core.bootstrap import initialize_runtime
from modules.agents import llm_planner as planner_module
from modules.agents.llm_planner import LLMPlanner


CONTEXT = {
    "active_app": "firefox",
    "current_website": "youtube",
}


def to_plain(value):
    if is_dataclass(value):
        return asdict(value)

    if isinstance(value, dict):
        return {
            key: to_plain(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [to_plain(item) for item in value]

    if hasattr(value, "__dict__"):
        return {
            key: to_plain(item)
            for key, item in vars(value).items()
        }

    return value


def inspect_plan(result):
    if result is None:
        return {
            "result_type": "REJECTED_NONE",
            "tasks": [],
            "actual_actions": [],
        }

    if isinstance(result, dict):
        return {
            "result_type": result.get("status", "DICTIONARY"),
            "status": result.get("status"),
            "tasks": [],
            "actual_actions": [],
            "raw_result": to_plain(result),
        }

    if not hasattr(result, "tasks"):
        return {
            "result_type": type(result).__name__,
            "tasks": [],
            "actual_actions": [],
            "raw_result": to_plain(result),
        }

    task_records = []
    actual_actions = []

    for task in result.tasks:
        task_data = to_plain(task)

        if not isinstance(task_data, dict):
            task_data = {"raw": str(task)}

        capability = task_data.get("capability")

        if isinstance(capability, str) and "." in capability:
            intent, target = capability.split(".", 1)
            action = [intent, target]

        elif task_data.get("intent") and task_data.get("target"):
            action = [
                task_data["intent"],
                task_data["target"],
            ]

        else:
            action = None

        if action:
            actual_actions.append(action)

        parameters = task_data.get("parameters", {})

        query = None

        if isinstance(parameters, dict):
            query = parameters.get("query")

        if query is None:
            query = task_data.get("query")

        task_records.append({
            "capability": capability,
            "action": action,
            "query": query,
            "raw_task": task_data,
        })

    return {
        "result_type": (
            "ACCEPTED_PLAN" if task_records else "EMPTY_PLAN"
        ),
        "goal": getattr(result, "goal", None),
        "tasks": task_records,
        "actual_actions": actual_actions,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--batch", type=int, default=1)
    parser.add_argument("--run-dir", required=True)

    args = parser.parse_args()

    batch_key = str(args.batch)
    run_dir = BASE_DIR / args.run_dir

    dataset_path = BASE_DIR / "test_cases.json"

    if not run_dir.exists():
        raise FileNotFoundError(run_dir)

    dataset = json.loads(
        dataset_path.read_text(encoding="utf-8")
    )

    tests = dataset["batches"][batch_key]["tests"]

    print("Initializing Ruby runtime...")
    initialize_runtime()

    planner = LLMPlanner()

    replay_results = []

    print("\nStarting production planner replay.")
    print("LLM inference: DISABLED")
    print("Action execution: DISABLED")

    for index, test in enumerate(tests, start=1):
        test_id = test["id"]
        goal = test["goal"]

        response_path = run_dir / f"{test_id}.response.txt"

        print(
            f"\n[{index}/{len(tests)}] "
            f"{test_id}: {goal}"
        )

        if not response_path.exists():
            print("  Missing raw response.")
            continue

        raw_response = response_path.read_text(
            encoding="utf-8"
        )

        call_info = {
            "called": False,
        }

        def fake_ask_llm(prompt):
            call_info["called"] = True
            call_info["prompt_characters"] = len(prompt)
            return raw_response

        captured_output = io.StringIO()

        try:
            with patch.object(
                planner_module,
                "ask_llm",
                new=fake_ask_llm,
            ):
                with contextlib.redirect_stdout(captured_output):
                    result = planner.plan(
                        goal,
                        context=CONTEXT.copy(),
                    )

            inspected = inspect_plan(result)

            expected_actions = test.get(
                "expected_actions", []
            )

            actual_actions = inspected["actual_actions"]

            action_match = (
                len(actual_actions) == 1
                and actual_actions[0] in expected_actions
            )

            record = {
                "test_id": test_id,
                "goal": goal,
                "llm_called": call_info["called"],
                "planner_result": inspected,
                "expected_actions": expected_actions,
                "action_match": action_match,
                "planner_log_tail": "\n".join(
                    captured_output.getvalue().splitlines()[-40:]
                ),
            }

            replay_results.append(record)

            print(
                f"  Result: {inspected['result_type']} | "
                f"LLM called: {call_info['called']} | "
                f"Action match: {action_match}"
            )

        except Exception as exc:
            record = {
                "test_id": test_id,
                "goal": goal,
                "llm_called": call_info["called"],
                "result_type": "ERROR",
                "error": repr(exc),
            }

            replay_results.append(record)

            print("  ERROR:", repr(exc))

    # --------------------------------------------------
    # Save results
    # --------------------------------------------------

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    output_path = (
        run_dir.parent
        / f"planner_replay_{timestamp}.json"
    )

    counts = {}

    for record in replay_results:
        outcome = record.get(
            "planner_result", {}
        ).get(
            "result_type",
            record.get("result_type", "ERROR"),
        )

        counts[outcome] = counts.get(outcome, 0) + 1

    summary = {
        "total_tests": len(replay_results),
        "outcomes": counts,
        "llm_calls": sum(
            record.get("llm_called", False)
            for record in replay_results
        ),
        "deterministic_decisions": sum(
            not record.get("llm_called", False)
            for record in replay_results
        ),
    }

    output = {
        "summary": summary,
        "results": replay_results,
    }

    output_path.write_text(
        json.dumps(output, indent=2, default=str),
        encoding="utf-8",
    )

    print("\n========== REPLAY SUMMARY ==========")
    print(json.dumps(summary, indent=2))
    print("\nSaved:", output_path)


if __name__ == "__main__":
    main()
