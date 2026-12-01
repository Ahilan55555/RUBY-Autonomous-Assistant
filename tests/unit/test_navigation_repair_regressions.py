import unittest
from unittest.mock import patch

from modules.agents.reasoning_agent import ReasoningAgent
from modules.agents.ui_agent import UIAgent
from modules.agents.iterative_gui import (
    BrowserStepVerifier,
    IterativeGUIExecutor,
    IterativeGUIPlanner,
)
from modules.automation.browser_tabs import BrowserTabController
from modules.automation.screen_actions import find_accessibility_text
from modules.automation.window_controller import get_application_window_id


def element(name, role="link", x=10, y=10):
    return {
        "name": name,
        "role": role,
        "bounds": {"x": x, "y": y, "width": 120, "height": 30},
        "states": ["showing", "visible", "enabled"],
    }


class TestUniqueExactElementSelection(unittest.TestCase):
    def setUp(self):
        self.agent = ReasoningAgent()

    def test_exact_match_rejects_partial_label(self):
        result = self.agent.find_best_element(
            [element("Search results")],
            role="link", text="Search", exact=True, require_unique=True,
        )
        self.assertIsNone(result)

    def test_exact_match_rejects_duplicate_labels(self):
        result = self.agent.find_best_element(
            [element("Videos", y=100), element("Videos", y=200)],
            role="link", text="Videos", exact=True, require_unique=True,
        )
        self.assertIsNone(result)

    def test_exact_unique_match_returns_single_target(self):
        expected = element("Videos")
        result = self.agent.find_best_element(
            [expected, element("Images", y=50)],
            role="link", text="Videos", exact=True, require_unique=True,
        )
        self.assertIs(result, expected)


class TestMouseContextClickSafety(unittest.TestCase):
    def setUp(self):
        self.agent = UIAgent.__new__(UIAgent)
        self.agent._get_valid_element_center = lambda item: (100, 200)

    def test_double_click_does_not_precede_with_left_click(self):
        with (
            patch("modules.agents.ui_agent.move_mouse") as move_mouse,
            patch("modules.agents.ui_agent.left_click") as left_click,
            patch("modules.agents.ui_agent.double_click") as double_click,
        ):
            result = self.agent.double_click({"bounds": {}})
        self.assertTrue(result["success"])
        move_mouse.assert_called_once_with(100, 200)
        double_click.assert_called_once_with()
        left_click.assert_not_called()

    def test_right_click_does_not_precede_with_left_click(self):
        with (
            patch("modules.agents.ui_agent.move_mouse") as move_mouse,
            patch("modules.agents.ui_agent.left_click") as left_click,
            patch("modules.agents.ui_agent.right_click") as right_click,
        ):
            result = self.agent.right_click({"bounds": {}})
        self.assertTrue(result["success"])
        move_mouse.assert_called_once_with(100, 200)
        right_click.assert_called_once_with()
        left_click.assert_not_called()


class TestStrictNavigationAndResultVerification(unittest.TestCase):
    def setUp(self):
        self.verifier = BrowserStepVerifier()

    def test_open_url_rejects_same_domain_wrong_path(self):
        result = self.verifier.verify_action(
            {
                "intent": "browser", "target": "open_url",
                "query": "https://www.youtube.com/watch?v=expected",
            },
            {"url": "https://example.com", "identity_verified": True},
            {
                "success": True, "identity_verified": True,
                "url": "https://www.youtube.com/shorts/wrong",
            },
            {"success": True},
        )
        self.assertNotEqual(result["status"], "success")

    def test_open_url_rejects_wrong_search_query(self):
        result = self.verifier.verify_action(
            {
                "intent": "browser", "target": "open_url",
                "query": "https://www.google.com/search?q=math&udm=7",
            },
            {"url": "https://example.com", "identity_verified": True},
            {
                "success": True, "identity_verified": True,
                "url": "https://www.google.com/search?q=physics&udm=7",
            },
            {"success": True},
        )
        self.assertNotEqual(result["status"], "success")

    def test_numbered_video_action_rejects_wrong_watch_video(self):
        result = self.verifier.verify_action(
            {
                "intent": "browser", "target": "click_element",
                "query": "link|Third video", "result_ordinal": 3,
                "result_href": "https://www.youtube.com/watch?v=third",
            },
            {
                "success": True, "identity_verified": True,
                "url": "https://www.google.com/search?q=math&udm=7",
            },
            {
                "success": True, "identity_verified": True,
                "url": "https://www.youtube.com/watch?v=first",
            },
            {"success": True},
        )
        self.assertNotEqual(result["status"], "success")

    def test_google_videos_filter_rejects_changed_search_phrase(self):
        result = self.verifier.verify_action(
            {
                "intent": "browser", "target": "click_element",
                "query": "link|Videos",
            },
            {
                "success": True, "identity_verified": True,
                "url": "https://www.google.com/search?q=math",
                "links": ["Videos"],
            },
            {
                "success": True, "identity_verified": True,
                "url": "https://www.google.com/search?q=physics&udm=7",
            },
            {"success": True},
        )
        self.assertNotEqual(result["status"], "success")

    def test_google_videos_filter_accepts_current_udm_vids_and_preserves_query(self):
        result = self.verifier.verify_action(
            {
                "intent": "browser",
                "target": "click_element",
                "query": "link|Videos",
            },
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.google.com/search?q=math",
                "links": ["Videos"],
            },
            {
                "success": True,
                "identity_verified": True,
                "url": (
                    "https://www.google.com/search?sca_esv=123&udm=vids"
                    "&q=math&sa=X&ved=example"
                ),
            },
            {"success": True},
        )
        self.assertEqual(result["status"], "success", result)

    def test_google_videos_goal_accepts_current_udm_vids(self):
        result = self.verifier.verify_goal(
            "Search Google for math and open Videos.",
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.google.com/search?udm=vids&q=math",
            },
            {
                "completed_steps": [
                    {
                        "task": {
                            "intent": "keyboard",
                            "target": "enter",
                            "query": "math",
                        },
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "success", result)

    def test_google_video_results_classifier_accepts_supported_markers(self):
        urls = (
            "https://www.google.com/search?q=math&tbm=vid",
            "https://www.google.com/search?q=math&udm=7",
            "https://www.google.com/search?q=math&udm=vids",
        )
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(
                    IterativeGUIPlanner._is_video_results_page(url)
                )

        self.assertFalse(
            IterativeGUIPlanner._is_video_results_page(
                "https://www.google.com/search?q=math&udm=isch"
            )
        )


    def test_google_videos_goal_requires_filter(self):
        result = self.verifier.verify_goal(
            "Search Google for math, open Videos, and play the third video.",
            {
                "success": True, "identity_verified": True,
                "url": "https://www.google.com/search?q=math",
            },
            {
                "completed_steps": [
                    {
                        "task": {"intent": "keyboard", "target": "enter", "query": "math"},
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "uncertain")

    def test_open_only_numbered_video_waits_for_video_destination(self):
        result = self.verifier.verify_goal(
            "Search Google for math, open Videos, and open the third video.",
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.google.com/search?q=math&udm=7",
            },
            {
                "completed_steps": [
                    {
                        "task": {
                            "intent": "keyboard",
                            "target": "enter",
                            "query": "math",
                        },
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "uncertain")

    def test_open_only_numbered_video_completes_at_matching_destination(self):
        video_url = "https://www.youtube.com/watch?v=third"
        result = self.verifier.verify_goal(
            "Search Google for math, open Videos, and open the third video.",
            {
                "success": True,
                "identity_verified": True,
                "url": video_url,
            },
            {
                "completed_steps": [
                    {
                        "task": {
                            "intent": "browser",
                            "target": "click_element",
                            "result_ordinal": 3,
                            "result_name": "Third video",
                            "result_href": video_url,
                        },
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "success", result)
        self.assertEqual(result["evidence"]["result_ordinal"], 3)
        self.assertTrue(result["evidence"]["video_opened"])

    def test_open_only_numbered_video_rejects_wrong_destination(self):
        result = self.verifier.verify_goal(
            "Search Google for math, open Videos, and open the third video.",
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.youtube.com/watch?v=first",
            },
            {
                "completed_steps": [
                    {
                        "task": {
                            "intent": "browser",
                            "target": "click_element",
                            "result_ordinal": 3,
                            "result_name": "Third video",
                            "result_href": "https://www.youtube.com/watch?v=third",
                        },
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "uncertain")

    def test_videos_filter_only_goal_can_finish_on_filtered_results(self):
        result = self.verifier.verify_goal(
            "Search Google for math and open Videos.",
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.google.com/search?q=math&udm=7",
            },
            {
                "completed_steps": [
                    {
                        "task": {
                            "intent": "keyboard",
                            "target": "enter",
                            "query": "math",
                        },
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "success", result)

    def test_numbered_playback_rejects_wrong_video_even_with_pause(self):
        result = self.verifier.verify_goal(
            "Search Google for math, open Videos, and play the third video.",
            {
                "success": True, "identity_verified": True,
                "url": "https://www.youtube.com/watch?v=first",
                "buttons": [{"name": "Pause"}],
            },
            {
                "completed_steps": [
                    {
                        "task": {
                            "result_ordinal": 3,
                            "result_href": "https://www.youtube.com/watch?v=third",
                        },
                        "verification": {"status": "success"},
                    },
                ],
            },
        )
        self.assertEqual(result["status"], "uncertain")

    def test_scroll_requires_observable_viewport_change(self):
        before = {
            "success": True,
            "identity_verified": True,
            "url": "https://www.google.com/search?q=math&udm=7",
            "accessibility_tree": [
                {
                    "role": "link", "name": "Video one",
                    "href": "https://www.youtube.com/watch?v=one",
                    "bounds": {"x": 20, "y": 100, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        after = {
            "success": True,
            "identity_verified": True,
            "url": before["url"],
            "accessibility_tree": [
                {
                    "role": "link", "name": "Video two",
                    "href": "https://www.youtube.com/watch?v=two",
                    "bounds": {"x": 20, "y": 100, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        result = self.verifier.verify_action(
            {"intent": "screen", "target": "scroll", "query": "down"},
            before,
            after,
            {"success": True},
        )
        self.assertEqual(result["status"], "success")

    def test_numbered_video_action_accepts_matching_watch_video(self):
        result = self.verifier.verify_action(
            {
                "intent": "browser", "target": "click_element",
                "query": "link|Third video", "result_ordinal": 3,
                "result_href": "https://www.youtube.com/watch?v=third",
            },
            {
                "success": True, "identity_verified": True,
                "url": "https://www.google.com/search?q=math&udm=7",
            },
            {
                "success": True, "identity_verified": True,
                "url": "https://youtube.com/watch?v=third",
            },
            {"success": True},
        )
        self.assertEqual(result["status"], "success")


class TestExplicitWindowBinding(unittest.TestCase):
    def test_accessibility_lookup_rejects_a_different_active_window(self):
        with (
            patch(
                "modules.automation.window_controller.get_active_window_info",
                return_value={"success": True, "window_id": "0x02"},
            ),
            patch(
                "modules.automation.window_controller.normalize_window_id",
                side_effect=lambda value: str(value).lower(),
            ),
            patch("modules.perception.manager.PerceptionManager") as manager,
        ):
            result = find_accessibility_text(
                "Videos",
                app="Firefox",
                window_id="0x01",
            )
        self.assertFalse(result["success"])
        self.assertIn("does not match", result["error"])
        manager.assert_not_called()

    def test_multiple_windows_are_not_arbitrarily_resolved(self):
        from types import SimpleNamespace

        with (
            patch(
                "modules.automation.window_controller.subprocess.run",
                return_value=SimpleNamespace(
                    returncode=0,
                    stdout="0x01\n0x02\n",
                    stderr="",
                ),
            ),
            patch(
                "modules.automation.window_controller.get_window_rect_by_id",
                return_value={
                    "success": True,
                    "width": 1200,
                    "height": 800,
                },
            ),
            patch(
                "modules.automation.window_controller.get_active_window_info",
                return_value={"success": False},
            ),
        ):
            result = get_application_window_id("firefox")
        self.assertFalse(result["success"])
        self.assertIn("refusing to guess", result["error"])

    def test_scroll_executor_is_limited_to_up_or_down(self):
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        executor.perception = type(
            "PerceptionStub",
            (),
            {
                "observe_page_detailed": lambda self, app: {
                    "success": True,
                    "identity_verified": True,
                }
            },
        )()
        with (
            patch("modules.automation.mouse_controller.scroll") as mouse_scroll,
            patch("modules.agents.iterative_gui.time.sleep"),
        ):
            result = executor.execute({
                "intent": "screen",
                "target": "scroll",
                "query": "down",
            })
        self.assertTrue(result["success"])
        mouse_scroll.assert_called_once_with(-4)

    def test_scroll_executor_rejects_unsupported_direction(self):
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        with patch("modules.automation.mouse_controller.scroll") as mouse_scroll:
            result = executor.execute({
                "intent": "screen",
                "target": "scroll",
                "query": "left",
            })
        self.assertFalse(result["success"])
        mouse_scroll.assert_not_called()


class TestBrowserTabDestinationMatching(unittest.TestCase):
    def test_matching_path_and_requested_query_parameters(self):
        self.assertTrue(
            BrowserTabController._destination_matches(
                "https://www.google.com/search?q=math&udm=7&client=firefox",
                "https://google.com/search?q=math&udm=7",
            )
        )

    def test_rejects_wrong_query_value(self):
        self.assertFalse(
            BrowserTabController._destination_matches(
                "https://www.google.com/search?q=physics&udm=7",
                "https://google.com/search?q=math&udm=7",
            )
        )

    def test_rejects_wrong_path(self):
        self.assertFalse(
            BrowserTabController._destination_matches(
                "https://www.youtube.com/shorts/abc",
                "https://youtube.com/watch?v=abc",
            )
        )


if __name__ == "__main__":
    unittest.main()
