import unittest
from unittest.mock import patch

from modules.agents.iterative_gui import (
    BrowserStepVerifier,
    IterativeGUIPlanner,
)


class TestIterativeGUIPlanner(unittest.TestCase):
    @patch("modules.agents.iterative_gui.ask_llm")
    def test_returns_exactly_one_allowed_action(self, mock_llm):
        mock_llm.return_value = (
            '{"decision":"execute","task":'
            '{"intent":"browser","target":"click_element",'
            '"query":"text_input|Search"},'
            '"expected_result":"Search input receives focus"}'
        )

        result = IterativeGUIPlanner().next_decision(
            "Search math on YouTube and play the first video",
            {"remaining_goal": "Search math", "action_history": []},
            {"identity_verified": True, "visible_text": ["YouTube"]},
        )

        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["target"], "click_element")
        self.assertEqual(result["task"]["query"], "text_input|Search")

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_rejects_compound_or_unlisted_action(self, mock_llm):
        mock_llm.return_value = (
            '{"decision":"execute","task":'
            '{"intent":"browser","target":"search_youtube",'
            '"query":"math"}}'
        )

        result = IterativeGUIPlanner().next_decision(
            "Search math on YouTube",
            {"remaining_goal": "Search math", "action_history": []},
            {"identity_verified": True},
        )

        self.assertEqual(result["decision"], "unsupported")


class TestBrowserStepVerifier(unittest.TestCase):
    def setUp(self):
        self.verifier = BrowserStepVerifier()

    def test_navigation_verified_from_observed_url(self):
        result = self.verifier.verify_action(
            {"intent": "browser", "target": "open_url", "query": "https://www.youtube.com"},
            {"url": "https://example.com", "identity_verified": True},
            {"success": True, "identity_verified": True, "url": "https://www.youtube.com"},
            {"success": False},  # Lost acknowledgement must not override state evidence.
        )
        self.assertEqual(result["status"], "success")

    def test_search_enter_verified_from_results_url(self):
        result = self.verifier.verify_action(
            {"intent": "keyboard", "target": "enter", "query": "math"},
            {"url": "https://www.youtube.com", "identity_verified": True},
            {"success": True, "identity_verified": True,
             "url": "https://www.youtube.com/results?search_query=math"},
            {"success": True},
        )
        self.assertEqual(result["status"], "success")

    def test_playback_requires_pause_evidence(self):
        observation = {
            "success": True,
            "identity_verified": True,
            "url": "https://www.youtube.com/watch?v=abc",
            "buttons": [{"name": "Pause"}],
        }
        session = {
            "completed_steps": [
                {
                    "task": {
                        "result_ordinal": 1,
                        "result_href": "https://www.youtube.com/watch?v=abc",
                    },
                    "verification": {"status": "success"},
                },
            ],
        }
        result = self.verifier.verify_goal(
            "Open YouTube, search math, and play the first video",
            observation,
            session,
        )
        self.assertEqual(result["status"], "success")

    def test_watch_url_without_pause_is_not_completion(self):
        observation = {
            "success": True,
            "identity_verified": True,
            "url": "https://www.youtube.com/watch?v=abc",
            "buttons": [{"name": "Play"}],
        }
        result = self.verifier.verify_goal(
            "Play the first YouTube video",
            observation,
            {},
        )
        self.assertEqual(result["status"], "uncertain")


if __name__ == "__main__":
    unittest.main()
