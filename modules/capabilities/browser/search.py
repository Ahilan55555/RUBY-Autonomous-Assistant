from core.plan import Plan
from core.task_builder import TaskBuilder
import time
from modules.agents.ui_agent import UIAgent
from modules.capabilities.base import Capability
from modules.perception.browser_observer import BrowserObserver
from modules.interpreters.browser import BrowserInterpreter
from modules.agents.decision_engine import DecisionEngine
from modules.agents.browser_navigation_agent import (
    BrowserNavigationAgent
)
from core.browser_states import BrowserState
from core.decision import Decision
import subprocess

from modules.automation.window_controller import (
    activate_window,
    find_window_by_exact_title,
    get_active_window_id,
)


class BrowserSearchCapability(Capability):

    def __init__(self):

        self.tasks = TaskBuilder()

        self.ui = UIAgent()

        self.navigator = BrowserNavigationAgent()

        self.observer = BrowserObserver()

        self.interpreter = BrowserInterpreter()

        self.decision_engine = DecisionEngine()

    def prepare(self, step, mission):
        mission.context.set(
            "search_query",
            step.query
        )

        mission.context.set(
            "search_target",
            step.target
        )

    @staticmethod
    def _normalize_window_id(window_id):
        """Normalize decimal and hexadecimal window IDs for comparison."""

        value = str(window_id).strip()

        if not value:
            return None

        try:
            return int(value, 0)
        except ValueError:
            try:
                return int(value, 10)
            except ValueError:
                return None

    def _get_verified_firefox_title(self, expected_window_id=None):
        """Select and verify the intended Firefox window for a browser goal.

        Prefer the active Firefox window. If the terminal or another app is
        foreground, Ruby may bootstrap the browser task only when exactly one
        Firefox window exists: it activates that exact window and verifies the
        activation before inspecting the browser identity. Multiple background
        Firefox windows remain ambiguous and are never guessed between.
        """

        active_window_id = None
        foreground_available = False

        if expected_window_id is None:
            active = get_active_window_id()
            if isinstance(active, dict) and active.get("success") is True:
                active_window_id = self._normalize_window_id(
                    active.get("window_id", "")
                )
                if active_window_id is None:
                    print(
                        "[Browser Capability] Active window ID is invalid; "
                        "refusing to guess."
                    )
                    return None
                foreground_available = True
            else:
                print(
                    "[Browser Capability] Active window is unavailable; "
                    "checking for one uniquely identifiable Firefox window."
                )

        try:
            result = subprocess.run(
                ["wmctrl", "-l"],
                capture_output=True,
                text=True,
                timeout=3,
                check=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            print("[Browser Capability] Window listing failed:", exc)
            return None

        windows = []
        for line in result.stdout.splitlines():
            parts = line.split(None, 3)
            if len(parts) != 4:
                continue

            window_id = self._normalize_window_id(parts[0])
            title = parts[3].strip()
            if window_id is None:
                continue

            if "mozilla firefox" in title.casefold():
                windows.append({
                    "window_id": window_id,
                    "window_title": title,
                })

        if expected_window_id is not None:
            expected_id = self._normalize_window_id(expected_window_id)
            if expected_id is None:
                print("[Browser Capability] Explicit Firefox window ID is invalid.")
                return None
            candidates = [
                window for window in windows
                if window["window_id"] == expected_id
            ]
        elif foreground_available and any(
            window["window_id"] == active_window_id for window in windows
        ):
            # When Firefox is already foreground, prefer that exact window,
            # even if other Firefox windows are also open.
            candidates = [
                window for window in windows
                if window["window_id"] == active_window_id
            ]
        else:
            # The CLI is necessarily foreground while a typed goal is entered.
            # A browser goal authorizes focusing Firefox, but only if the
            # desktop exposes exactly one possible Firefox target.
            candidates = windows

        if len(candidates) != 1:
            print(
                "[Browser Capability] Firefox selection is ambiguous or "
                "no unique Firefox window exists.",
                "Candidates:",
                len(candidates),
            )
            return None

        selected = candidates[0]

        # Do not steal focus when the correct Firefox window is already active.
        # For an explicit window ID, the caller owns subsequent activation.
        needs_activation = (
            expected_window_id is None
            and (
                not foreground_available
                or selected["window_id"] != active_window_id
            )
        )

        if needs_activation:
            activation = activate_window(
                hex(selected["window_id"]),
                expected_title_fragment="Mozilla Firefox",
            )
            if (
                not isinstance(activation, dict)
                or activation.get("success") is not True
                or self._normalize_window_id(
                    activation.get("window_id", "")
                ) != selected["window_id"]
            ):
                print(
                    "[Browser Capability] Could not safely activate the "
                    "unique Firefox window:",
                    activation,
                )
                return None

        resolved = self.navigator._resolve_verified_window(
            selected["window_title"]
        )
        if not isinstance(resolved, dict) or resolved.get("success") is not True:
            print(
                "[Browser Capability] Firefox identity verification failed.",
                {
                    "selected_window_id": hex(selected["window_id"]),
                    "selected_window_title": selected["window_title"],
                    "resolution_result": resolved,
                },
            )
            return None

        resolved_id = self._normalize_window_id(
            resolved.get("window_id", "")
        )
        if resolved_id != selected["window_id"]:
            print("[Browser Capability] Window identity mismatch.")
            return None

        print(
            "[Browser Capability] Selected verified Firefox window:",
            selected["window_title"],
        )
        return selected
    def build_plan(
        self,
        step,
        mission
    ):

        query = step.query

        print(
            ">>> BROWSER QUERY =",
            repr(query)
        )

        target = step.target



        print("\n===== ENSURE WEBSITE =====")

        print("\n===== ENSURE WEBSITE =====")


        # Step 1: Find and verify one unambiguous Firefox window.
        expected_window_id = mission.context.get(
            "expected_window_id"
        )

        window_info = self._get_verified_firefox_title(
            expected_window_id=expected_window_id
        )

        if window_info is None:
            print(
                "[Browser Capability] Navigation aborted because "
                "the foreground Firefox window could not be selected "
                "and verified."
            )
            return None


        window_id = window_info["window_id"]
        window_title = window_info["window_title"]

        print(
            "[Browser Capability] Verified target window:",
            window_title,
        )

        # Step 2: Navigate only within the explicitly identified window.
        if target == "search_google":
            navigation_success = self.navigator.open_google(
                policy="current",
                window_title=window_title,
            )

        elif target == "search_youtube":
            navigation_success = self.navigator.open_youtube(
                policy="current",
                window_title=window_title,
            )

        elif target == "ask_chatgpt":
            navigation_success = self.navigator.open_chatgpt(
                policy="current",
                window_title=window_title,
            )

        else:
            print(f"Unknown browser target: {target}")
            return None

        # Step 3: Stop if navigation was not verified.
        if not navigation_success:
            print(
                "[Browser Capability] Navigation failed or could not "
                "be verified. Aborting plan creation."
            )
            return None

        time.sleep(2)


        print("==========================\n")

        print("\n========== BROWSER TARGET ==========")
        print(target)
        print("===================================\n")

        if target == "search_google":

            textbox = self.ui.find_best_in_verified_browser_page(
                app="Firefox",
                role="text_input"
            )

        elif target == "search_youtube":

            textbox = self.ui.find_best_in_verified_browser_page(
                app="Firefox",
                role="text_input"
            )

        elif target == "ask_chatgpt":

            textbox = self.ui.find_best_in_verified_browser_page(
                app="Firefox",
                role="entry",
                text="Chat with ChatGPT"
            )

        else:
            textbox = None


        print("\n========== TEXTBOX ==========")
        print(textbox)
        print("=============================\n")

        if textbox is None:

            return None

        task = self.tasks.search(

            textbox,

            query

        )

        task.parameters["expected_window_id"] = window_id
        task.parameters["browser_window_title"] = window_title

        print("\n========== ACTION QUEUE ==========")

        for action in task.action_queue:
            print(action)

        print("===============================\n")

        goal_map = {

            "search_google": "Search Google",

            "search_youtube": "Search YouTube",

            "ask_chatgpt": "Ask ChatGPT"

        }

        plan = Plan(
            goal=goal_map.get(
                target,
                "Browser Action"
            )
        )

        plan.add_task(

            task

        )

        return plan



    def observe(self):

        return self.observer.observe()

    def apply_result(
        self,
        mission,
        decision
    ):
        result = {
            "action": decision.action,
            "reason": decision.reason,
        }

        # decide() has already verified that a Google or YouTube
        # search reached BrowserState.SEARCH_RESULTS before allowing
        # the search mission to continue.
        target = mission.context.get("search_target")

        if (
            decision.action == "continue"
            and target in ("search_google", "search_youtube")
        ):
            result["verified"] = True

        return result

    def cleanup(
        self,
        mission
    ):

        pass

    def interpret(
        self,
        observation
    ):

        return self.interpreter.interpret(
            observation
        )

    def decide(
        self,
        interpretation,
        mission
    ):
        target = mission.context.get("search_target")

        # A successful observation alone does not prove that a
        # Google or YouTube search has completed.
        if target in ("search_google", "search_youtube"):
            if not interpretation.success:
                return Decision(
                    action="abort",
                    reason="Could not verify the browser state."
                )

            if interpretation.state != BrowserState.SEARCH_RESULTS:
                return Decision(
                    action="abort",
                    reason=(
                        f"Search was not verified. Expected search results "
                        f"for {target}, but observed "
                        f"{interpretation.state}."
                    )
                )

        return self.decision_engine.decide(
            mission,
            interpretation
        )
