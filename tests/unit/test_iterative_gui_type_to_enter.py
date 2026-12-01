import json
import unittest
from unittest.mock import patch

from modules.agents.iterative_gui import IterativeGUIPlanner


class FakeEditableNode:
    def __init__(self, value):
        self.value = value

    def queryEditableText(self):
        return self

    def getText(self, start, end):
        return self.value


def make_observation(label="Search", focused=True, value="math"):
    return {
        "success": True,
        "identity_verified": True,
        "url": "https://www.google.com/",
        "accessibility_tree": [
            {
                "role": "entry",
                "name": label,
                "states": ["focused"] if focused else ["showing", "visible", "enabled"],
                "node": FakeEditableNode(value),
            }
        ],
    }


def make_session(intent="keyboard", target="type",
                 query="math", status="success"):
    return {
        "remaining_goal": "Search math on Google",
        "action_history": [
            {
                "task": {
                    "intent": intent,
                    "target": target,
                    "query": query,
                },
                "verification": {"status": status},
            }
        ],
    }


class TestVerifiedTypingToEnterTransition(unittest.TestCase):

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_verified_search_typing_forces_enter(self, mock_llm):
        result = IterativeGUIPlanner().next_decision(
            "Search math on Google",
            make_session(),
            make_observation(),
        )

        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["intent"], "keyboard")
        self.assertEqual(result["task"]["target"], "enter")
        self.assertEqual(result["task"]["query"], "math")
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_uncertain_typing_does_not_force_enter(self, mock_llm):
        mock_llm.return_value = json.dumps({
            "decision": "unsupported",
            "reason": "Fallback planner was called.",
        })

        result = IterativeGUIPlanner().next_decision(
            "Search math on Google",
            make_session(status="uncertain"),
            make_observation(),
        )

        self.assertEqual(result["decision"], "unsupported")
        mock_llm.assert_called_once()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_refocuses_search_input_when_autocomplete_moves_focus(self, mock_llm):
        result = IterativeGUIPlanner().next_decision(
            "Search math on Google",
            make_session(),
            make_observation(focused=False, value="math"),
        )

        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["intent"], "browser")
        self.assertEqual(result["task"]["target"], "click_element")
        self.assertEqual(result["task"]["query"], "text_input|Search")
        mock_llm.assert_not_called()

    def test_enters_after_verified_refocus_click(self):
        session = make_session(
            intent="browser",
            target="click_element",
            query="text_input|Search",
            status="success",
        )
        result = IterativeGUIPlanner().next_decision(
            'Search Google for "math"',
            session,
            make_observation(focused=True, value="math"),
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["intent"], "keyboard")
        self.assertEqual(result["task"]["target"], "enter")
        self.assertEqual(result["task"]["query"], "math")

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_ambiguous_focus_after_typing_fails_closed(self, mock_llm):
        observation = make_observation(focused=True, value="math")
        observation["accessibility_tree"].append({
            "role": "entry",
            "name": "Other search",
            "states": ["focused"],
            "node": FakeEditableNode(""),
        })

        result = IterativeGUIPlanner().next_decision(
            "Search math on Google",
            make_session(),
            observation,
        )

        self.assertEqual(result["decision"], "unsupported")
        self.assertIn("Multiple browser inputs", result["reason"])
        mock_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_enter_not_forced_for_non_search_input(self, mock_llm):
        mock_llm.return_value = json.dumps({
            "decision": "unsupported",
            "reason": "Fallback planner was called.",
        })

        result = IterativeGUIPlanner().next_decision(
            "Search math on Google",
            make_session(),
            make_observation(label="Address bar"),
        )

        self.assertEqual(result["decision"], "unsupported")
        mock_llm.assert_called_once()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_enter_not_repeated_after_previous_enter(self, mock_llm):
        mock_llm.return_value = json.dumps({
            "decision": "unsupported",
            "reason": "Fallback planner was called.",
        })

        result = IterativeGUIPlanner().next_decision(
            "Search math on Google",
            make_session(target="enter"),
            make_observation(),
        )

        self.assertEqual(result["decision"], "unsupported")
        mock_llm.assert_called_once()


if __name__ == "__main__":
    unittest.main()
