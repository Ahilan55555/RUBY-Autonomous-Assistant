from modules.agents.ui_agent import (
    UIAgent
)

from modules.agents.verification_agent import (
    VerificationAgent
)

from modules.automation.mouse_controller import scroll

from modules.automation.window_controller import get_active_window_id
class Executor:

    def __init__(
        self
    ):

        self.ui = UIAgent()

        self.verifier = VerificationAgent()


    def execute(
        self,
        action
    ):

        if action.action == "click":

            result = self.ui.click(
                action.target
            )

            if not result["success"]:
                return result

            return {
                "success": True,
                "action": "click_executed"
            }


        elif action.action == "double_click":

            return self.ui.double_click(
                action.target
            )


        elif action.action == "right_click":

            return self.ui.right_click(
                action.target
            )


        elif action.action == "hover":

            return self.ui.hover(
                action.target
            )


        elif action.action == "type":

            result = self.ui.type(
                action.text
            )

            if not result["success"]:
                return result

            return {
                "success": True
            }


        elif action.action == "press":

            return self.ui.press(
                action.key
            )
        elif action.action == "hotkey":

            return self.ui.hotkey(
                action.keys
            )


        elif action.action == "wait":

            return self.ui.wait(
                action.seconds
            )

        elif action.action == "scroll":

            return scroll(
                action.amount
            )


        return {
            "success": False,
            "error": f"Unknown action: {action.action}"
        }

    def _check_expected_window(self, expected_window_id):
        """Verify that the expected desktop window is still foreground."""

        active_result = get_active_window_id()

        if not isinstance(active_result, dict):
            return {
                "success": False,
                "error": "Could not verify the active window.",
            }

        if active_result.get("success") is not True:
            return {
                "success": False,
                "error": "Could not verify the active window.",
            }

        active_id = str(
            active_result.get("window_id", "")
        ).strip().lower()

        expected_id = str(
            expected_window_id
        ).strip().lower()

        if not active_id or active_id != expected_id:
            return {
                "success": False,
                "error": (
                    "Browser action aborted: the expected window "
                    "is no longer active."
                ),
                "expected_window_id": expected_id,
                "active_window_id": active_id or None,
            }

        return {"success": True}


    def execute_queue(self, queue, expected_window_id=None):
        results = []

        for action in queue:
            # Preserve existing behavior for tasks without a window guard.
            # Wait actions do not interact with the desktop.
            if (
                expected_window_id is not None
                and action.action != "wait"
            ):
                window_check = self._check_expected_window(
                    expected_window_id
                )

                if not window_check["success"]:
                    return {
                        "success": False,
                        "results": results,
                        "error": window_check["error"],
                        "window_check": window_check,
                    }

            result = self.execute(action)
            results.append(result)

            if not isinstance(result, dict) or result.get("success") is not True:
                return {
                    "success": False,
                    "results": results,
                    "error": (
                        result.get("error", "Action failed.")
                        if isinstance(result, dict)
                        else "Action returned an invalid result."
                    ),
                }

        return {
            "success": True,
            "results": results,
        }