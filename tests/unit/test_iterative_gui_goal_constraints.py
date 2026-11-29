import unittest
from unittest.mock import patch

from modules.agents.iterative_gui import BrowserStepVerifier, IterativeGUIPlanner


class TestVideoResultOrdinalConstraints(unittest.TestCase):

    def test_extracts_third_video(self):
        self.assertEqual(
            IterativeGUIPlanner._requested_video_ordinal(
                "Search Google for math and play the third video"
            ),
            3,
        )

    def test_extracts_numeric_ordinal(self):
        self.assertEqual(
            IterativeGUIPlanner._requested_video_ordinal(
                "Play the 3rd video"
            ),
            3,
        )

    def test_returns_none_when_no_ordinal_is_requested(self):
        self.assertIsNone(
            IterativeGUIPlanner._requested_video_ordinal(
                "Search for math videos"
            )
        )

    def test_extracts_video_number_phrase(self):
        self.assertEqual(
            IterativeGUIPlanner._requested_video_ordinal("Play video number 4"),
            4,
        )

    def test_extracts_numeric_video_ordinal(self):
        self.assertEqual(
            IterativeGUIPlanner._requested_video_ordinal("Play the 3rd video"),
            3,
        )

    def test_video_candidates_are_sorted_and_filtered(self):
        observation = {
            "url": "https://www.google.com/search?q=math&udm=7",
            "accessibility_tree": [
                {
                    "role": "link", "name": "Video three",
                    "href": "https://www.youtube.com/watch?v=three",
                    "bounds": {"x": 20, "y": 500, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Videos",
                    "href": "https://www.google.com/search?q=math&tbm=vid",
                    "bounds": {"x": 20, "y": 50, "width": 80, "height": 30},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Video one",
                    "href": "https://www.youtube.com/watch?v=one",
                    "bounds": {"x": 20, "y": 200, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Video two",
                    "href": "https://www.youtube.com/watch?v=two",
                    "bounds": {"x": 20, "y": 350, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Math article",
                    "href": "https://example.com/math",
                    "bounds": {"x": 20, "y": 650, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        candidates = IterativeGUIPlanner._visible_video_result_candidates(observation)
        self.assertEqual(
            [item["name"] for item in candidates],
            ["Video one", "Video two", "Video three"],
        )

    def test_mixed_platform_results_keep_displayed_order(self):
        observation = {
            "accessibility_tree": [
                {
                    "role": "link", "name": "First",
                    "href": "https://www.youtube.com/watch?v=one",
                    "bounds": {"x": 10, "y": 100, "width": 200, "height": 35},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Second",
                    "href": "https://www.youtube.com/watch?v=two",
                    "bounds": {"x": 10, "y": 200, "width": 200, "height": 35},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Third — Facebook",
                    "href": "https://www.facebook.com/watch/?v=three",
                    "bounds": {"x": 10, "y": 300, "width": 200, "height": 35},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        candidates = IterativeGUIPlanner._visible_video_result_candidates(observation)
        self.assertEqual(
            [candidate["name"] for candidate in candidates],
            ["First", "Second", "Third — Facebook"],
        )
        self.assertEqual(
            candidates[2]["url"],
            "https://www.facebook.com/watch/?v=three",
        )

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_scrolls_when_requested_result_is_not_yet_visible(self, mock_llm):
        goal = "Search Google for math, open Videos, and play the third video."
        observation = {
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
                {
                    "role": "link", "name": "Video two",
                    "href": "https://www.youtube.com/watch?v=two",
                    "bounds": {"x": 20, "y": 200, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        result = IterativeGUIPlanner().next_decision(
            goal,
            {"remaining_goal": goal, "action_history": []},
            observation,
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["intent"], "screen")
        self.assertEqual(result["task"]["target"], "scroll")
        self.assertEqual(result["task"]["query"], "down")
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_enforces_third_candidate_even_if_llm_suggests_first(self, mock_llm):
        mock_llm.return_value = (
            '{"decision":"execute","task":{"intent":"browser",'
            '"target":"click_element","query":"link|Video one"},'
            '"expected_result":"Open the requested video"}'
        )
        observation = {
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
                {
                    "role": "link", "name": "Video two",
                    "href": "https://www.youtube.com/watch?v=two",
                    "bounds": {"x": 20, "y": 200, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
                {
                    "role": "link", "name": "Video three",
                    "href": "https://www.youtube.com/watch?v=three",
                    "bounds": {"x": 20, "y": 300, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        goal = "Search Google for math, open Videos, and play the third video."
        result = IterativeGUIPlanner().next_decision(
            goal,
            {"remaining_goal": goal, "action_history": []},
            observation,
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["query"], "link|Video three")
        self.assertEqual(result["task"]["result_ordinal"], 3)
        self.assertEqual(
            result["task"]["result_href"],
            "https://www.youtube.com/watch?v=three",
        )

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_refuses_to_substitute_when_third_candidate_is_not_visible(self, mock_llm):
        mock_llm.return_value = (
            '{"decision":"execute","task":{"intent":"browser",'
            '"target":"click_element","query":"link|Video one"}}'
        )
        observation = {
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
                {
                    "role": "link", "name": "Video two",
                    "href": "https://www.youtube.com/watch?v=two",
                    "bounds": {"x": 20, "y": 200, "width": 300, "height": 40},
                    "states": ["showing", "visible", "enabled"],
                },
            ],
        }
        goal = "Search Google for math, open Videos, and play the third video."
        result = IterativeGUIPlanner().next_decision(
            goal,
            {"remaining_goal": goal, "action_history": []},
            observation,
        )
        # The controller now scrolls before the planner is asked to click.
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["target"], "scroll")
        self.assertEqual(result["task"]["query"], "down")

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_prompt_does_not_replace_third_result_with_first(self, mock_llm):
        captured = {}

        def fake_llm(prompt):
            captured["prompt"] = prompt
            return (
                '{"decision":"unsupported",'
                '"reason":"Regression test"}'
            )

        mock_llm.side_effect = fake_llm

        goal = (
            "Open Google, search math, go to the Videos section, "
            "and play the third video."
        )

        result = IterativeGUIPlanner().next_decision(
            goal,
            {
                "remaining_goal": goal,
                "action_history": [],
            },
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.google.com/",
            },
        )

        prompt = captured["prompt"].casefold()

        self.assertEqual(result["decision"], "unsupported")
        self.assertIn("requested video result number: 3", prompt)
        self.assertNotIn("choose the first visible video result", prompt)
        self.assertNotIn("play the first result", prompt)


class TestThirdPartyVideoPlaybackVerification(unittest.TestCase):
    def setUp(self):
        self.verifier = BrowserStepVerifier()
        self.goal = (
            'Search Google for "Boston Dynamics Atlas robot", open Videos, '
            "identify the third video result in displayed order, and play it."
        )
        self.facebook_third = "https://www.facebook.com/watch/?v=third"

    def make_session(self):
        return {
            "completed_steps": [
                {
                    "task": {
                        "result_ordinal": 3,
                        "result_name": "Third — Facebook",
                        "result_href": self.facebook_third,
                    },
                    "verification": {"status": "success"},
                }
            ]
        }

    def test_accepts_pause_evidence_for_the_exact_third_facebook_result(self):
        observation = {
            "success": True,
            "identity_verified": True,
            "url": self.facebook_third,
            "buttons": [{"name": "Pause"}],
        }
        result = self.verifier.verify_goal(
            self.goal,
            observation,
            self.make_session(),
        )
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["evidence"]["result_ordinal"], 3)
        self.assertTrue(result["evidence"]["pause_control"])

    def test_rejects_pause_evidence_for_a_different_facebook_video(self):
        observation = {
            "success": True,
            "identity_verified": True,
            "url": "https://www.facebook.com/watch/?v=first",
            "buttons": [{"name": "Pause"}],
        }
        result = self.verifier.verify_goal(
            self.goal,
            observation,
            self.make_session(),
        )
        self.assertEqual(result["status"], "uncertain")

    def test_rejects_facebook_video_page_without_pause_control(self):
        observation = {
            "success": True,
            "identity_verified": True,
            "url": self.facebook_third,
            "buttons": [{"name": "Play"}],
        }
        result = self.verifier.verify_goal(
            self.goal,
            observation,
            self.make_session(),
        )
        self.assertEqual(result["status"], "uncertain")


if __name__ == "__main__":
    unittest.main()
