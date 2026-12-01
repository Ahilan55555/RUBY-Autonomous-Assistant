"""Regression tests for browser-goal routing."""

import unittest
from unittest.mock import AsyncMock, Mock, patch

import core.router as router


COMPOUND_GOAL = (
    'Search Google for "Boston Dynamics Atlas robot", open the Videos section, '
    "identify the third video result in the displayed order, and play that exact result. "
    "Do not open the first or second result. Verify the selected video's identity "
    "and playback before reporting success."
)


class IterativeGuiRoutingTests(unittest.IsolatedAsyncioTestCase):
    def _common_patches(self):
        stack = __import__("contextlib").ExitStack()
        stack.enter_context(patch.object(router, "save_command"))
        stack.enter_context(patch.object(router, "store_experience"))
        stack.enter_context(patch.object(router, "classify", return_value="COMMAND"))
        conversation = Mock()
        conversation.has_pending.return_value = False
        stack.enter_context(patch.object(router, "conversation_manager", conversation))
        stack.enter_context(patch.object(router.threading, "Thread", return_value=Mock()))
        return stack

    async def test_simple_google_search_reaches_controller_before_parser(self):
        goal = 'Search Google for "Boston Dynamics Atlas robot".'
        parser = Mock()
        controller = Mock()
        controller.run.return_value = {"status": "completed", "summary": "Verified search."}

        with self._common_patches() as stack:
            stack.enter_context(patch.object(router, "parse_command", parser))
            stack.enter_context(patch.object(router, "GoalExecutionController", return_value=controller))
            stack.enter_context(patch.object(router, "IterativeGUIPlanner"))
            stack.enter_context(patch.object(router, "IterativeGUIExecutor"))
            stack.enter_context(patch.object(router, "IterativeGUIObserver"))
            stack.enter_context(patch.object(router, "BrowserStepVerifier"))

            await router.handle_command(goal)

        parser.assert_not_called()
        controller.run.assert_called_once_with(goal)

    async def test_compound_video_goal_reaches_controller_before_parser(self):
        parser = Mock()
        controller = Mock()
        controller.run.return_value = {
            "status": "completed",
            "summary": "The requested third result was verified.",
        }

        with self._common_patches() as stack:
            stack.enter_context(patch.object(router, "parse_command", parser))
            stack.enter_context(patch.object(router, "GoalExecutionController", return_value=controller))
            stack.enter_context(patch.object(router, "IterativeGUIPlanner"))
            stack.enter_context(patch.object(router, "IterativeGUIExecutor"))
            stack.enter_context(patch.object(router, "IterativeGUIObserver"))
            stack.enter_context(patch.object(router, "BrowserStepVerifier"))

            await router.handle_command(COMPOUND_GOAL)

        parser.assert_not_called()
        controller.run.assert_called_once_with(COMPOUND_GOAL)

    async def test_unverified_controller_outcome_is_not_reported_as_success(self):
        controller = Mock()
        controller.run.return_value = {
            "status": "uncertain",
            "reason": "Playback evidence was not available.",
        }

        with self._common_patches() as stack:
            stack.enter_context(patch.object(router, "GoalExecutionController", return_value=controller))
            stack.enter_context(patch.object(router, "IterativeGUIPlanner"))
            stack.enter_context(patch.object(router, "IterativeGUIExecutor"))
            stack.enter_context(patch.object(router, "IterativeGUIObserver"))
            stack.enter_context(patch.object(router, "BrowserStepVerifier"))
            output = __import__("io").StringIO()
            stack.enter_context(patch("sys.stdout", output))

            await router.handle_command(COMPOUND_GOAL)

        output_text = output.getvalue().casefold()
        self.assertIn("stopped because", output_text)
        self.assertIn("could not safely verify", output_text)
        self.assertNotIn("browser task completed", output_text)

    def test_one_step_web_goals_route_but_firefox_launch_stays_desktop_command(self):
        self.assertTrue(router.should_use_iterative_gui_goal("Search Google for robotics", None))
        self.assertTrue(router.should_use_iterative_gui_goal("Open YouTube", None))
        self.assertTrue(router.should_use_iterative_gui_goal("Open https://example.com", None))
        self.assertFalse(router.should_use_iterative_gui_goal("Open Firefox", None))


if __name__ == "__main__":
    unittest.main()
