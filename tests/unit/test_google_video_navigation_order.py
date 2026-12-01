import unittest
from unittest.mock import patch

from modules.agents.iterative_gui import IterativeGUIPlanner


GOAL = "Search Google for math, open Videos, and open the third video."


def make_session(query="math"):
    return {
        "remaining_goal": GOAL,
        "action_history": [
            {
                "task": {"intent": "keyboard", "target": "enter", "query": query},
                "verification": {"status": "success"},
            }
        ],
    }


def make_observation(*, identity_verified=True, href=None, duplicate=False):
    link = {
        "role": "link",
        "name": "Videos",
        "states": ["showing", "visible", "enabled"],
    }
    if href is not None:
        link["href"] = href
    links = [link, dict(link)] if duplicate else [link]
    return {
        "success": True,
        "identity_verified": identity_verified,
        "url": "https://www.google.com/search?q=math&sca_esv=123",
        "accessibility_tree": links,
    }


class TestGoogleVideoNavigationOrder(unittest.TestCase):
    @patch("modules.agents.iterative_gui.ask_llm")
    def test_google_all_page_returns_videos_click_before_llm(self, mock_llm):
        observation = make_observation(
            href="https://www.google.com/search?udm=vids&q=math"
        )
        result = IterativeGUIPlanner().next_decision(
            GOAL, make_session(), observation
        )

        self.assertEqual(result["decision"], "execute", result)
        self.assertEqual(result["task"]["intent"], "browser")
        self.assertEqual(result["task"]["target"], "click_element")
        self.assertEqual(result["task"]["query"], "link|Videos")
        self.assertNotIn("result_ordinal", result["task"])
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_rejects_videos_link_for_different_query(self, mock_llm):
        observation = make_observation(
            href="https://www.google.com/search?udm=vids&q=physics"
        )
        result = IterativeGUIPlanner().next_decision(
            GOAL, make_session(), observation
        )

        self.assertEqual(result["decision"], "unsupported", result)
        self.assertIn("does not preserve", result["reason"])
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_rejects_ambiguous_videos_links(self, mock_llm):
        result = IterativeGUIPlanner().next_decision(
            GOAL, make_session(), make_observation(duplicate=True)
        )

        self.assertEqual(result["decision"], "unsupported", result)
        self.assertIn("exactly one", result["reason"])
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_rejects_unverified_google_observation(self, mock_llm):
        result = IterativeGUIPlanner().next_decision(
            GOAL,
            make_session(),
            make_observation(identity_verified=False),
        )

        self.assertEqual(result["decision"], "unsupported", result)
        self.assertIn("identity-verified", result["reason"])
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_rejects_url_query_not_matching_verified_enter(self, mock_llm):
        observation = make_observation()
        observation["url"] = "https://www.google.com/search?q=physics"
        result = IterativeGUIPlanner().next_decision(
            GOAL, make_session(query="math"), observation
        )

        self.assertEqual(result["decision"], "unsupported", result)
        self.assertIn("differs", result["reason"])
        mock_llm.assert_not_called()


if __name__ == "__main__":
    unittest.main()
