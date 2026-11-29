import unittest
from unittest.mock import Mock, patch

from modules.capabilities.browser.search import BrowserSearchCapability


class TestBrowserSearchWindowSafety(unittest.TestCase):

    def setUp(self):
        self.capability = BrowserSearchCapability()

    @staticmethod
    def wmctrl_output(window_id, title):
        # wmctrl -l format: ID, desktop, host, title
        return f"{window_id}  0  localhost  {title}\n"

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    def test_accepts_verified_foreground_firefox(
        self,
        mock_run,
        mock_active,
    ):
        title = "Example — Mozilla Firefox"

        mock_active.return_value = {
            "success": True,
            "window_id": "0x123",
        }

        mock_run.return_value = Mock(
            stdout=self.wmctrl_output("0x123", title),
            returncode=0,
        )

        self.capability.navigator._resolve_verified_window = Mock(
            return_value={
                "success": True,
                "window_id": "0x123",
            }
        )

        result = self.capability._get_verified_firefox_title()

        self.assertEqual(
            result,
            {
                "window_id": 291,
                "window_title": title,
            },
        )
        self.capability.navigator._resolve_verified_window.assert_called_once_with(
            title
        )

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    @patch(
        "modules.capabilities.browser.search.activate_window"
    )
    def test_activates_unique_firefox_when_terminal_is_foreground(
        self,
        mock_activate,
        mock_run,
        mock_active,
    ):
        title = "Background browser — Mozilla Firefox"
        mock_active.return_value = {
            "success": True,
            "window_id": "0x456",
        }
        mock_run.return_value = Mock(
            stdout=(
                self.wmctrl_output("0x123", title)
                + self.wmctrl_output("0x456", "Terminal")
            ),
            returncode=0,
        )
        mock_activate.return_value = {
            "success": True,
            "window_id": "0x123",
            "title": title,
        }
        resolver = Mock(
            return_value={"success": True, "window_id": "0x123"}
        )
        self.capability.navigator._resolve_verified_window = resolver

        result = self.capability._get_verified_firefox_title()

        self.assertEqual(
            result,
            {"window_id": 291, "window_title": title},
        )
        mock_activate.assert_called_once_with(
            "0x123",
            expected_title_fragment="Mozilla Firefox",
        )
        resolver.assert_called_once_with(title)

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    def test_prefers_active_firefox_when_multiple_firefox_windows_exist(
        self,
        mock_run,
        mock_active,
    ):
        active_title = "Active — Mozilla Firefox"
        mock_active.return_value = {
            "success": True,
            "window_id": "0x123",
        }
        mock_run.return_value = Mock(
            stdout=(
                self.wmctrl_output("0x123", active_title)
                + self.wmctrl_output("0x124", "Other — Mozilla Firefox")
            ),
            returncode=0,
        )
        resolver = Mock(
            return_value={"success": True, "window_id": "0x123"}
        )
        self.capability.navigator._resolve_verified_window = resolver

        result = self.capability._get_verified_firefox_title()

        self.assertEqual(result["window_id"], 291)
        self.assertEqual(result["window_title"], active_title)
        resolver.assert_called_once_with(active_title)

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    @patch(
        "modules.capabilities.browser.search.activate_window"
    )
    def test_refuses_multiple_firefox_windows_when_terminal_is_foreground(
        self,
        mock_activate,
        mock_run,
        mock_active,
    ):
        mock_active.return_value = {
            "success": True,
            "window_id": "0x456",
        }
        mock_run.return_value = Mock(
            stdout=(
                self.wmctrl_output("0x123", "One — Mozilla Firefox")
                + self.wmctrl_output("0x124", "Two — Mozilla Firefox")
                + self.wmctrl_output("0x456", "Terminal")
            ),
            returncode=0,
        )
        resolver = Mock()
        self.capability.navigator._resolve_verified_window = resolver

        result = self.capability._get_verified_firefox_title()

        self.assertIsNone(result)
        mock_activate.assert_not_called()
        resolver.assert_not_called()

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    @patch(
        "modules.capabilities.browser.search.activate_window"
    )
    def test_selects_unique_firefox_when_foreground_window_unavailable(
        self,
        mock_activate,
        mock_run,
        mock_active,
    ):
        title = "Example — Mozilla Firefox"
        mock_active.return_value = {
            "success": False,
            "error": "Active window unavailable",
        }
        mock_run.return_value = Mock(
            stdout=self.wmctrl_output("0x123", title),
            returncode=0,
        )
        mock_activate.return_value = {
            "success": True,
            "window_id": "0x123",
            "title": title,
        }
        resolver = Mock(
            return_value={"success": True, "window_id": "0x123"}
        )
        self.capability.navigator._resolve_verified_window = resolver

        result = self.capability._get_verified_firefox_title()

        self.assertEqual(
            result,
            {"window_id": 291, "window_title": title},
        )
        mock_activate.assert_called_once_with(
            "0x123",
            expected_title_fragment="Mozilla Firefox",
        )
        resolver.assert_called_once_with(title)

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    @patch(
        "modules.capabilities.browser.search.activate_window"
    )
    def test_aborts_if_unique_firefox_activation_fails(
        self,
        mock_activate,
        mock_run,
        mock_active,
    ):
        mock_active.return_value = {
            "success": True,
            "window_id": "0x456",
        }
        mock_run.return_value = Mock(
            stdout=(
                self.wmctrl_output("0x123", "Example — Mozilla Firefox")
                + self.wmctrl_output("0x456", "Terminal")
            ),
            returncode=0,
        )
        mock_activate.return_value = {
            "success": False,
            "error": "Activation refused",
        }
        resolver = Mock()
        self.capability.navigator._resolve_verified_window = resolver

        result = self.capability._get_verified_firefox_title()

        self.assertIsNone(result)
        resolver.assert_not_called()


    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    def test_rejects_window_identity_mismatch(
        self,
        mock_run,
        mock_active,
    ):
        title = "Example — Mozilla Firefox"

        mock_active.return_value = {
            "success": True,
            "window_id": "0x123",
        }

        mock_run.return_value = Mock(
            stdout=self.wmctrl_output("0x123", title),
            returncode=0,
        )

        self.capability.navigator._resolve_verified_window = Mock(
            return_value={
                "success": True,
                "window_id": "0x999",
            }
        )

        result = self.capability._get_verified_firefox_title()

        self.assertIsNone(result)

    def test_normalizes_decimal_and_hexadecimal_window_ids(self):
        decimal_id = str(int("0x02400017", 16))
        hexadecimal_id = "0x02400017"

        self.assertEqual(
            self.capability._normalize_window_id(decimal_id),
            self.capability._normalize_window_id(hexadecimal_id),
        )
    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    def test_uses_expected_window_id_instead_of_foreground(
        self,
        mock_run,
        mock_active,
    ):
        expected_title = "YouTube — Mozilla Firefox"

        # Firefox is the intended window, but the foreground window
        # is a terminal. The supplied ID must take precedence.
        mock_active.return_value = {
            "success": True,
            "window_id": "0x456",
        }

        mock_run.return_value = Mock(
            stdout=(
                self.wmctrl_output(
                    "0x123",
                    expected_title,
                )
                + self.wmctrl_output(
                    "0x456",
                    "Terminal",
                )
            ),
            returncode=0,
        )

        self.capability.navigator._resolve_verified_window = Mock(
            return_value={
                "success": True,
                "window_id": "0x123",
            }
        )

        result = self.capability._get_verified_firefox_title(
            expected_window_id="0x123"
        )

        self.assertEqual(
            result,
            {
                "window_id": 291,
                "window_title": expected_title,
            },
        )

        mock_active.assert_not_called()

    @patch(
        "modules.capabilities.browser.search.get_active_window_id"
    )
    @patch(
        "modules.capabilities.browser.search.subprocess.run"
    )
    def test_rejects_expected_window_if_it_is_not_firefox(
        self,
        mock_run,
        mock_active,
    ):
        mock_run.return_value = Mock(
            stdout=self.wmctrl_output(
                "0x123",
                "Terminal",
            ),
            returncode=0,
        )

        result = self.capability._get_verified_firefox_title(
            expected_window_id="0x123"
        )

        self.assertIsNone(result)
        mock_active.assert_not_called()

if __name__ == "__main__":
    unittest.main()
