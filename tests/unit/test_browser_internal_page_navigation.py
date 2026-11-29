import unittest
from unittest.mock import Mock, patch

from modules.automation.browser_tabs import BrowserTabController


class TestInternalFirefoxNavigationContext(unittest.TestCase):

    def setUp(self):
        self.controller = BrowserTabController()

    def test_internal_new_tab_is_navigation_context_not_web_identity(self):
        from modules.perception.manager import is_internal_firefox_navigation_url

        frame = object()
        document = object()
        self.controller._get_application = Mock(return_value=object())

        with patch(
            "modules.automation.browser_tabs.find_browser_frame",
            return_value={"success": True, "frame": frame},
        ), patch(
            "modules.automation.browser_tabs.find_selected_browser_document_in_frame",
            return_value={
                "success": True,
                "tab_name": "New Tab",
                "document_name": "Firefox Home",
                "document": document,
            },
        ), patch(
            "modules.automation.browser_tabs.get_browser_url_in_frame",
            return_value="about:newtab",
        ), patch(
            "modules.automation.browser_tabs.get_document_url",
            return_value="about:newtab",
        ):
            result = self.controller.inspect_window(
                "New Tab — Mozilla Firefox"
            )

        self.assertTrue(result["success"])
        self.assertFalse(result["identity_verified"])
        self.assertTrue(result["navigation_context_verified"])
        self.assertTrue(is_internal_firefox_navigation_url("about:newtab"))
        self.assertFalse(is_internal_firefox_navigation_url("about:config"))

    def test_unknown_about_page_is_not_authorized_for_navigation(self):
        from modules.perception.manager import is_internal_firefox_navigation_url

        self.assertFalse(is_internal_firefox_navigation_url("about:config"))
        self.controller.inspect_window = Mock(return_value={
            "success": True,
            "identity_verified": False,
            "navigation_context_verified": False,
            "document_url": "about:config",
        })

        with patch(
            "modules.automation.window_controller.find_window_by_exact_title",
            return_value={"success": True, "window_id": "0x00000123"},
        ), patch("subprocess.run") as run, patch(
            "modules.automation.browser_tabs.activate_window"
        ) as activate:
            result = self.controller.navigate_current_tab(
                "https://www.google.com",
                window_title="about:config — Mozilla Firefox",
            )

        self.assertFalse(result["success"])
        self.assertEqual(self.controller.inspect_window.call_count, 1)
        activate.assert_not_called()
        run.assert_not_called()

    def test_verified_new_tab_can_navigate_to_google_and_verify_destination(self):
        internal = {
            "success": True,
            "identity_verified": False,
            "navigation_context_verified": True,
            "document_url": "about:newtab",
        }
        google = {
            "success": True,
            "identity_verified": True,
            "navigation_context_verified": False,
            "document_url": "https://www.google.com/",
        }
        self.controller.inspect_window = Mock(
            side_effect=[internal, internal, google]
        )

        def fake_run(command, **kwargs):
            if command[:2] == ["wmctrl", "-l"]:
                return type("Completed", (), {
                    "returncode": 0,
                    "stdout": "0x00000123 0 localhost Google — Mozilla Firefox\\n",
                    "stderr": "",
                })()
            return type("Completed", (), {
                "returncode": 0,
                "stdout": "",
                "stderr": "",
            })()

        with patch(
            "modules.automation.window_controller.find_window_by_exact_title",
            return_value={"success": True, "window_id": "0x00000123"},
        ), patch(
            "modules.automation.browser_tabs.activate_window",
            return_value={"success": True},
        ), patch("subprocess.run", side_effect=fake_run) as run, patch(
            "time.sleep"
        ), patch("time.monotonic", side_effect=[0.0, 0.0]):
            result = self.controller.navigate_current_tab(
                "https://www.google.com",
                window_title="New Tab — Mozilla Firefox",
            )

        self.assertTrue(result["success"], result)
        self.assertEqual(self.controller.inspect_window.call_count, 3)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertIn(
            ["xdotool", "type", "--clearmodifiers", "--delay", "30", "--", "https://www.google.com"],
            commands,
        )
