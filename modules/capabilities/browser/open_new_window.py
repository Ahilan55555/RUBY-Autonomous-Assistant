import shutil
import subprocess
import time
from core.plan import Plan
from core.task import Task
from modules.capabilities.base import Capability


class BrowserOpenNewWindowCapability(Capability):
    """Open a separate Firefox window without reusing the current one."""

    def prepare(self, step, mission):
        pass

    def build_plan(self, step, mission):
        task = Task(
            name="Open New Firefox Window",
            capability="browser.open_new_window",
            parameters={}
        )

        plan = Plan(goal="Open a new Firefox window")
        plan.add_task(task)
        return plan

    def _visible_firefox_window_ids(self):
        """
        Return visible Firefox window IDs.

        Returns None when window detection is unavailable.
        """
        if shutil.which("xdotool") is None:
            return None

        try:
            result = subprocess.run(
                [
                    "xdotool",
                    "search",
                    "--onlyvisible",
                    "--class",
                    "firefox"
                ],
                capture_output=True,
                text=True,
                timeout=2
            )

            # Exit code 1 can mean no matching windows were found.
            if result.returncode not in (0, 1):
                return None

            return {
                line.strip()
                for line in result.stdout.splitlines()
                if line.strip()
            }

        except (OSError, subprocess.TimeoutExpired):
            return None

    def execute(self, task, mission):
        if shutil.which("firefox") is None:
            return {
                "success": False,
                "action": "open_new_window",
                "verified": False,
                "error": "Firefox executable was not found."
            }

        # Record visible Firefox windows before launching.
        before_ids = self._visible_firefox_window_ids()

        try:
            subprocess.Popen(
                ["firefox", "--new-window", "about:blank"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True
            )

        except OSError as error:
            return {
                "success": False,
                "action": "open_new_window",
                "request_submitted": False,
                "verified": False,
                "error": f"{type(error).__name__}: {error}"
            }

        # Without a reliable baseline, we cannot confirm a new window.
        if before_ids is None:
            return {
                "success": True,
                "action": "open_new_window",
                "request_submitted": True,
                "verified": False,
                "message": (
                    "Firefox launch was requested, but window detection "
                    "is unavailable. The new window could not be verified."
                )
            }

        # Wait up to five seconds for a new visible Firefox window ID.
        deadline = time.monotonic() + 5

        while time.monotonic() < deadline:
            time.sleep(0.25)

            current_ids = self._visible_firefox_window_ids()

            if current_ids is None:
                break

            new_ids = current_ids - before_ids

            if new_ids:
                return {
                    "success": True,
                    "action": "open_new_window",
                    "request_submitted": True,
                    "verified": True,
                    "new_window_ids": sorted(new_ids),
                    "message": (
                        "A new visible Firefox window was detected."
                    )
                }

        return {
            "success": True,
            "action": "open_new_window",
            "request_submitted": True,
            "verified": False,
            "message": (
                "Firefox launch was requested, but no new visible "
                "Firefox window was detected within five seconds."
            )
        }

    def observe(self):
        return None

    def interpret(self, observation):
        return observation

    def decide(self, interpretation, mission):
        return None

    def apply_result(self, mission, interpretation):
        return interpretation

    def cleanup(self, mission):
        pass
