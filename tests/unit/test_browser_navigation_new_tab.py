import unittest
from unittest.mock import Mock, patch

from modules.agents.browser_navigation_agent import BrowserNavigationAgent


class TestBrowserNavigationNewTab(unittest.TestCase):
    def setUp(self):
        self.agent = BrowserNavigationAgent()

    @patch("modules.agents.browser_navigation_agent.update_state")
    def test_new_policy_uses_verified_new_tab_controller(self, mock_update_state):
        self.agent.tabs.open_new_tab = Mock(return_value={
            "success": True,
            "verified": True,
            "actual_url": "https://www.youtube.com/",
        })

        result = self.agent._open_destination(
            url="https://www.youtube.com",
            expected_domain="youtube.com",
            website_name="youtube",
            policy="new",
            window_title="Example — Mozilla Firefox",
        )

        self.assertTrue(result)
        self.agent.tabs.open_new_tab.assert_called_once_with(
            "https://www.youtube.com",
            window_title="Example — Mozilla Firefox",
        )
        mock_update_state.assert_any_call("active_app", "firefox")
        mock_update_state.assert_any_call("current_website", "youtube")

    @patch("modules.agents.browser_navigation_agent.update_state")
    def test_new_policy_rejects_unverified_controller_result(
        self, mock_update_state
    ):
        self.agent.tabs.open_new_tab = Mock(return_value={
            "success": True,
            "verified": False,
        })

        result = self.agent._open_destination(
            url="https://www.youtube.com",
            expected_domain="youtube.com",
            website_name="youtube",
            policy="new",
            window_title="Example — Mozilla Firefox",
        )

        self.assertFalse(result)
        mock_update_state.assert_not_called()

    @patch("modules.agents.browser_navigation_agent.update_state")
    def test_new_policy_rejects_failed_controller_result(
        self, mock_update_state
    ):
        self.agent.tabs.open_new_tab = Mock(return_value={
            "success": False,
            "verified": False,
            "error": "Could not identify window",
        })

        result = self.agent._open_destination(
            url="https://www.youtube.com",
            expected_domain="youtube.com",
            website_name="youtube",
            policy="new",
            window_title="Example — Mozilla Firefox",
        )

        self.assertFalse(result)
        mock_update_state.assert_not_called()

    def test_new_policy_requires_explicit_window_title(self):
        result = self.agent._open_destination(
            url="https://www.youtube.com",
            expected_domain="youtube.com",
            website_name="youtube",
            policy="new",
            window_title=None,
        )

        self.assertFalse(result)
        self.agent.tabs.open_new_tab = Mock()
        self.agent.tabs.open_new_tab.assert_not_called()

    def test_current_policy_does_not_use_new_tab_controller(self):
        self.agent.tabs.open_new_tab = Mock()

        # Window verification fails safely before current-tab navigation.
        self.agent._resolve_verified_window = Mock(return_value={
            "success": False,
            "error": "Test: window unavailable",
        })

        result = self.agent._open_destination(
            url="https://www.youtube.com",
            expected_domain="youtube.com",
            website_name="youtube",
            policy="current",
            window_title="Example — Mozilla Firefox",
        )

        self.assertFalse(result)
        self.agent.tabs.open_new_tab.assert_not_called()


if __name__ == "__main__":
    unittest.main()
