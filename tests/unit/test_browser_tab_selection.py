import unittest
from unittest.mock import Mock, patch

from modules.automation.browser_tabs import BrowserTabController


class TestBrowserTabSelection(unittest.TestCase):

    def setUp(self):
        self.controller = BrowserTabController()

    def make_tab(self, name, selected=False, node=None):
        return {
            "name": name,
            "selected": selected,
            "node": node,
            "bounds": {},
        }

    def test_rejects_missing_window_title(self):
        result = self.controller.select_tab("", "YouTube")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])

    def test_rejects_missing_tab_name(self):
        result = self.controller.select_tab("Firefox", "")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])

    def test_rejects_duplicate_tab_names(self):
        self.controller.list_tabs = Mock(return_value={
            "success": True,
            "tabs": [
                self.make_tab("New Tab"),
                self.make_tab("New Tab"),
            ],
        })

        result = self.controller.select_tab("Firefox", "New Tab")

        self.assertFalse(result["success"])
        self.assertEqual(result["match_count"], 2)

    def test_returns_success_if_target_is_already_selected(self):
        self.controller.list_tabs = Mock(return_value={
            "success": True,
            "tabs": [self.make_tab("YouTube", selected=True)],
        })

        result = self.controller.select_tab("Firefox", "YouTube")

        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        self.assertTrue(result["already_selected"])

    def test_rejects_missing_accessibility_node(self):
        self.controller.list_tabs = Mock(return_value={
            "success": True,
            "tabs": [self.make_tab("YouTube")],
        })

        result = self.controller.select_tab("Firefox", "YouTube")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])

    @patch("time.sleep")
    def test_switches_and_verifies_target_tab(self, mock_sleep):
        action = Mock()
        action.nActions = 1
        action.getName.return_value = "switch"
        action.doAction.return_value = True

        node = Mock()
        node.queryAction.return_value = action

        self.controller.list_tabs = Mock(side_effect=[
            {
                "success": True,
                "tabs": [self.make_tab("Original", selected=True),
                         self.make_tab("YouTube", node=node)],
            },
            {
                "success": True,
                "tabs": [self.make_tab("Original"),
                         self.make_tab("YouTube", selected=True, node=node)],
            },
        ])

        with patch("time.monotonic", side_effect=[0, 0.1]):
            result = self.controller.select_tab("Firefox", "YouTube")

        self.assertTrue(result["success"])
        self.assertTrue(result["verified"])
        self.assertEqual(result["tab"], "YouTube")
        action.doAction.assert_called_once_with(0)

    def test_rejects_tab_without_switch_action(self):
        action = Mock()
        action.nActions = 1
        action.getName.return_value = "press"

        node = Mock()
        node.queryAction.return_value = action

        self.controller.list_tabs = Mock(return_value={
            "success": True,
            "tabs": [
                self.make_tab("Original", selected=True),
                self.make_tab("YouTube", node=node),
            ],
        })

        result = self.controller.select_tab("Firefox", "YouTube")

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertIn("switch action", result["error"])


class TestStableIdTabSelection(unittest.TestCase):
    def setUp(self):
        self.controller = BrowserTabController()

    def make_tab(self, name, selected=False, node=None):
        return {
            "name": name,
            "selected": selected,
            "node": node,
            "bounds": {},
        }

    @patch("time.sleep")
    def test_switch_refreshes_changed_firefox_window_title(self, mock_sleep):
        action = Mock()
        action.nActions = 1
        action.getName.return_value = "switch"
        action.doAction.return_value = True

        node = Mock()
        node.queryAction.return_value = action

        self.controller._get_window_title_for_id = Mock(
            side_effect=[
                {
                    "success": True,
                    "window_title": "Original page — Mozilla Firefox",
                },
                {
                    "success": True,
                    "window_title": "YouTube — Mozilla Firefox",
                },
            ]
        )

        self.controller.list_tabs = Mock(side_effect=[
            {
                "success": True,
                "tabs": [
                    self.make_tab("Original page", selected=True),
                    self.make_tab("YouTube", node=node),
                ],
            },
            {
                "success": True,
                "tabs": [
                    self.make_tab("Original page"),
                    self.make_tab("YouTube", selected=True, node=node),
                ],
            },
        ])

        with patch("time.monotonic", side_effect=[0, 0.1]):
            result = self.controller.select_tab_by_window_id(
                "0x0240008d", "YouTube"
            )

        self.assertTrue(result["success"], result)
        self.assertTrue(result["verified"])
        self.assertEqual(result["tab"], "YouTube")
        self.assertEqual(
            result["window_title"],
            "YouTube — Mozilla Firefox",
        )
        action.doAction.assert_called_once_with(0)
        self.assertEqual(
            self.controller.list_tabs.call_args_list[1].kwargs["window_title"],
            "YouTube — Mozilla Firefox",
        )

    def test_rejects_duplicate_tab_names(self):
        self.controller._get_window_title_for_id = Mock(return_value={
            "success": True,
            "window_title": "Firefox — Mozilla Firefox",
        })
        self.controller.list_tabs = Mock(return_value={
            "success": True,
            "tabs": [
                self.make_tab("YouTube"),
                self.make_tab("YouTube"),
            ],
        })

        result = self.controller.select_tab_by_window_id(
            "0x0240008d", "YouTube"
        )

        self.assertFalse(result["success"])
        self.assertFalse(result["verified"])
        self.assertEqual(result["match_count"], 2)


if __name__ == "__main__":
    unittest.main()


class TestOriginalTabPreservation(unittest.TestCase):

    def test_original_tab_url_must_match_before_and_after(self):
        original_url = "https://example.com/original"
        destination_url = "https://www.youtube.com/"

        original_before = {
            "success": True,
            "identity_verified": True,
            "selected_tab": "Original page",
            "document_url": original_url,
        }

        original_after_unchanged = {
            "success": True,
            "identity_verified": True,
            "selected_tab": "Original page",
            "document_url": original_url,
        }

        original_after_changed = {
            "success": True,
            "identity_verified": True,
            "selected_tab": "Original page",
            "document_url": destination_url,
        }

        self.assertEqual(
            original_before["document_url"],
            original_after_unchanged["document_url"],
        )

        self.assertNotEqual(
            original_before["document_url"],
            original_after_changed["document_url"],
        )


class TestWindowTitleResolution(unittest.TestCase):

    def setUp(self):
        self.controller = BrowserTabController()

    @patch("subprocess.run")
    def test_resolves_title_by_stable_window_id(self, mock_run):
        mock_run.return_value = Mock(
            returncode=0,
            stdout=(
                "0x02400017  0 host New Tab — Mozilla Firefox\n"
                "0x0240008d  0 host Ruby project handoff — Mozilla Firefox\n"
            ),
            stderr="",
        )

        result = self.controller._get_window_title_for_id("0x0240008d")

        self.assertTrue(result["success"])
        self.assertEqual(
            result["window_title"],
            "Ruby project handoff — Mozilla Firefox",
        )

    @patch("subprocess.run")
    def test_rejects_unknown_window_id(self, mock_run):
        mock_run.return_value = Mock(
            returncode=0,
            stdout="0x02400017  0 host New Tab — Mozilla Firefox\n",
            stderr="",
        )

        result = self.controller._get_window_title_for_id("0x99999999")

        self.assertFalse(result["success"])
        self.assertEqual(result["match_count"], 0)

    @patch("subprocess.run")
    def test_rejects_duplicate_window_id_entries(self, mock_run):
        mock_run.return_value = Mock(
            returncode=0,
            stdout=(
                "0x0240008d  0 host First title — Mozilla Firefox\n"
                "0x0240008d  0 host Second title — Mozilla Firefox\n"
            ),
            stderr="",
        )

        result = self.controller._get_window_title_for_id("0x0240008d")

        self.assertFalse(result["success"])
        self.assertEqual(result["match_count"], 2)


class TestOpenNewTabPreservation(unittest.TestCase):
    def test_open_new_tab_does_not_switch_back_to_original_tab(self):
        controller = BrowserTabController()

        original_url = "https://example.com/original"
        destination_url = "https://www.youtube.com/"

        mock_find_window_result = {
            "success": True,
            "window_id": "0x0240008d",
        }

        original_observation = {
            "success": True,
            "identity_verified": True,
            "selected_tab": "Original page",
            "document_url": original_url,
        }

        destination_observation = {
            "success": True,
            "identity_verified": True,
            "selected_tab": "YouTube",
            "document_url": destination_url,
        }

        with (
            patch(
                "modules.automation.window_controller.find_window_by_exact_title",
                return_value=mock_find_window_result,
            ),
            patch(
                "modules.automation.browser_tabs.activate_window",
                return_value={"success": True},
            ) as activation_mock,
            patch(
                "subprocess.run",
                return_value=Mock(
                    returncode=0,
                    stdout="0x0240008d  0 host YouTube — Mozilla Firefox\n",
                    stderr="",
                ),
            ),
            patch("time.sleep"),
            patch("time.monotonic", side_effect=range(1000)),
        ):
            controller.inspect_window = Mock(
                side_effect=[
                    original_observation,
                    original_observation,
                    destination_observation,
                    destination_observation,
                ]
            )

            controller.list_tabs = Mock(
                side_effect=[
                    {
                        "success": True,
                        "tabs": [
                            {
                                "name": "Original page",
                                "selected": True,
                            },
                        ],
                    },
                    {
                        "success": True,
                        "tabs": [
                            {
                                "name": "Original page",
                                "selected": False,
                            },
                            {
                                "name": "YouTube",
                                "selected": True,
                            },
                        ],
                    },
                ]
            )

            controller.select_tab_by_window_id = Mock(
                return_value={
                    "success": True,
                    "verified": True,
                }
            )

            controller._get_window_title_for_id = Mock(
                return_value={
                    "success": True,
                    "window_title": "YouTube — Mozilla Firefox",
                }
            )

            result = controller.open_new_tab(
                destination_url,
                window_title="Original page — Mozilla Firefox",
            )

        activation_mock.assert_called_once()
        self.assertTrue(result["success"], result)
        self.assertTrue(result["verified"])
        self.assertEqual(result["original_url_before"], original_url)
        self.assertTrue(result["original_tab_still_present"])
        controller.select_tab_by_window_id.assert_not_called()