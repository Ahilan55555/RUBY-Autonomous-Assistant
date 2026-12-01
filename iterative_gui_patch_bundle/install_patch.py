from pathlib import Path
from datetime import datetime
import shutil
import sys


def backup(path: Path) -> None:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = path.with_name(path.name + f".before_iterative_gui_{stamp}.bak")
    shutil.copy2(path, backup_path)
    print(f"Backup: {backup_path}")


def main() -> int:
    if len(sys.argv) > 1:
        root = Path(sys.argv[1]).expanduser().resolve()
    else:
        root = Path.cwd().resolve()

    if not (root / "core/router.py").exists():
        print(f"Not a Ruby project root: {root}")
        return 2

    router_path = root / "core/router.py"
    contracts_path = root / "core/capability_contracts.py"
    source_module = Path(__file__).parent / "modules/agents/iterative_gui.py"
    source_test = Path(__file__).parent / "tests/unit/test_iterative_gui.py"
    module_path = root / "modules/agents/iterative_gui.py"
    test_path = root / "tests/unit/test_iterative_gui.py"

    for path in (router_path, contracts_path, source_module, source_test):
        if not path.exists():
            print(f"Required file missing: {path}")
            return 2

    router = router_path.read_text()
    contracts = contracts_path.read_text()

    import_anchor = "from modules.agents.adaptive_planner import (\n    AdaptivePlanner\n)"
    import_addition = import_anchor + "\n\nfrom modules.agents.goal_execution_controller import (\n    GoalExecutionController\n)\nfrom modules.agents.iterative_gui import (\n    IterativeGUIPlanner,\n    IterativeGUIExecutor,\n    BrowserStepVerifier,\n    should_use_iterative_gui_goal,\n)\nfrom modules.perception.browser_observer import BrowserObserver"

    route_marker = "        if not plan:\n"
    route_block = '''        # Browser GUI goals use the observe-act-observe controller.
        # The initial plan above is only a routing hint; its tasks are NOT executed.
        if should_use_iterative_gui_goal(command, plan):
            iterative_goal = command
            if follow_up_answer:
                iterative_goal += "\\nUser clarification: " + str(follow_up_answer)

            controller = GoalExecutionController(
                planner=IterativeGUIPlanner(),
                executor=IterativeGUIExecutor(),
                observer=BrowserObserver(),
                verifier=BrowserStepVerifier(),
                max_steps=30,
            )
            iterative_result = controller.run(iterative_goal)
            status = iterative_result.get("status")

            if status == "completed":
                message = iterative_result.get("summary") or "The browser task completed and its final state was verified."
            elif status == "clarification":
                message = iterative_result.get("question") or "I need one clarification before continuing."
                conversation_manager.set_clarification(
                    original_command=command,
                    question=message,
                    context=iterative_result,
                )
            elif status == "uncertain":
                message = "I stopped because I could not safely verify the latest browser action. " + str(iterative_result.get("reason", ""))
            elif status == "unsupported":
                message = "I cannot safely perform that browser step: " + str(iterative_result.get("reason", ""))
            else:
                message = "The browser workflow stopped with status " + str(status) + ". " + str(iterative_result.get("reason", iterative_result.get("error", "")))

            print("\\nAssistant:\\n")
            print(message)
            threading.Thread(
                target=speak,
                args=(message,),
                daemon=True,
            ).start()
            return

'''

    # Validate all insertion points before changing anything.
    if import_anchor not in router:
        print("Could not find the expected AdaptivePlanner import block in core/router.py")
        return 3
    if route_marker not in router:
        print("Could not find the expected 'if not plan:' insertion point in core/router.py")
        return 3
    if 'LEGACY_ACTION_CONTRACTS = {' not in contracts:
        print("Could not find LEGACY_ACTION_CONTRACTS in core/capability_contracts.py")
        return 3
    if module_path.exists():
        print(f"Refusing to overwrite existing file: {module_path}")
        return 4

    # Back up existing files before modifying them.
    backup(router_path)
    backup(contracts_path)

    # Install the new controller/planner/executor/verifier module and tests.
    module_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_module, module_path)
    if test_path.exists():
        backup(test_path)
    shutil.copy2(source_test, test_path)

    # Register a validated legacy contract for the verified-browser click primitive.
    if '("browser", "click_element")' not in contracts:
        contracts = contracts.replace(
            'LEGACY_ACTION_CONTRACTS = {',
            'LEGACY_ACTION_CONTRACTS = {\n    ("browser", "click_element"): REQUIRED_QUERY,',
            1,
        )
        contracts_path.write_text(contracts)

    # Add the imports and route block. Do not change the existing static task loop.
    router = router.replace(import_anchor, import_addition, 1)
    router = router.replace(route_marker, route_block + route_marker, 1)
    router_path.write_text(router)

    print("\nIterative GUI patch installed.")
    print("Next: run the compile and unit-test commands in the instructions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
