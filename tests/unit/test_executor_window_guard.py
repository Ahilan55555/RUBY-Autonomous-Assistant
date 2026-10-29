import unittest
from unittest.mock import Mock, patch

from core.executor import Executor
from core.action import Action


class TestExecutorWindowGuard(unittest.TestCase):

    def setUp(self):
        self.executor = Executor()
        self.executor.execute = Mock(
            return_value={"success": True}
        )

    @patch("core.executor.get_active_window_id")
    def test_action_proceeds_when_expected_window_is_active(
        self,
        mock_active,
    ):
        mock_active.return_value = {
            "success": True,
            "window_id": "0x123",
        }

        result = self.executor.execute_queue(
            [Action(action="type", text="math")],
            expected_window_id="0x123",
        )

        self.assertTrue(result["success"])
        self.executor.execute.assert_called_once()

    @patch("core.executor.get_active_window_id")
    def test_action_is_blocked_when_window_changes(
        self,
        mock_active,
    ):
        mock_active.return_value = {
            "success": True,
            "window_id": "0x456",
        }

        result = self.executor.execute_queue(
            [
                Action(action="type", text="math"),
                Action(action="press", key="enter"),
            ],
            expected_window_id="0x123",
        )

        self.assertFalse(result["success"])
        self.assertIn("no longer active", result["error"])
        self.executor.execute.assert_not_called()

    @patch("core.executor.get_active_window_id")
    def test_stops_remaining_actions_after_window_changes(
        self,
        mock_active,
    ):
        mock_active.side_effect = [
            {"success": True, "window_id": "0x123"},
            {"success": True, "window_id": "0x456"},
        ]

        result = self.executor.execute_queue(
            [
                Action(action="click", target=object()),
                Action(action="type", text="math"),
                Action(action="press", key="enter"),
            ],
            expected_window_id="0x123",
        )

        self.assertFalse(result["success"])
        self.executor.execute.assert_called_once()

    @patch("core.executor.get_active_window_id")
    def test_missing_active_window_fails_closed(
        self,
        mock_active,
    ):
        mock_active.return_value = {
            "success": False,
            "error": "Unavailable",
        }

        result = self.executor.execute_queue(
            [Action(action="type", text="math")],
            expected_window_id="0x123",
        )

        self.assertFalse(result["success"])
        self.executor.execute.assert_not_called()

    @patch("core.executor.get_active_window_id")
    def test_unguarded_queue_preserves_existing_behavior(
        self,
        mock_active,
    ):
        result = self.executor.execute_queue(
            [Action(action="type", text="math")]
        )

        self.assertTrue(result["success"])
        mock_active.assert_not_called()
        self.executor.execute.assert_called_once()


if __name__ == "__main__":
    unittest.main()