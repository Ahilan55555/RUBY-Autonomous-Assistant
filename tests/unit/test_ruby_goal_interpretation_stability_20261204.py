import unittest
from modules.agents.iterative_gui import IterativeGUIPlanner


class TestGoalInterpretationStability(unittest.TestCase):
    def setUp(self):
        self.planner = IterativeGUIPlanner()

    def test_extracts_search_phrase_before_videos_navigation_and_play(self):
        self.assertEqual(
            self.planner._extract_explicit_search_query(
                "open google search math go to videos section and play the third video"
            ),
            "math",
        )

    def test_extracts_search_phrase_with_comma_then_open_videos(self):
        self.assertEqual(
            self.planner._extract_explicit_search_query(
                "Search Google for robotics, then open the Videos tab and play third video"
            ),
            "robotics",
        )

    def test_does_not_trim_legitimate_video_search_term(self):
        self.assertEqual(
            self.planner._extract_explicit_search_query("Search Google for math videos"),
            "math videos",
        )

    def test_quoted_search_phrase_remains_unchanged(self):
        self.assertEqual(
            self.planner._extract_explicit_search_query(
                'Search Google for "math and videos", then open Videos'
            ),
            "math and videos",
        )

    def test_detects_normal_third_video(self):
        self.assertEqual(self.planner._requested_video_ordinal("play the third video"), 3)

    def test_detects_contextual_asr_viro_variant(self):
        self.assertEqual(self.planner._requested_video_ordinal("play the third viro"), 3)

    def test_detects_contextual_asr_veero_variant(self):
        self.assertEqual(self.planner._requested_video_ordinal("watch the third veero"), 3)

    def test_does_not_treat_unrelated_viro_as_video(self):
        self.assertIsNone(self.planner._requested_video_ordinal("the third viro article"))

    def test_google_bootstrap_is_allowed_before_search_submission(self):
        result = self.planner._google_search_bootstrap_decision(
            "open google search math go to videos section and play third video",
            {"remaining_goal": "goal", "action_history": []},
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.youtube.com/watch?v=abc",
            },
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["query"], "https://www.google.com")

    def test_google_bootstrap_does_not_restart_after_verified_search(self):
        result = self.planner._google_search_bootstrap_decision(
            "open google search math go to videos section and play third video",
            {
                "remaining_goal": "goal",
                "action_history": [{
                    "task": {"intent": "keyboard", "target": "enter", "query": "math"},
                    "verification": {"status": "success"},
                }],
            },
            {
                "success": True,
                "identity_verified": True,
                "url": "https://www.youtube.com/watch?v=abc",
            },
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
