import unittest
from unittest.mock import patch

from modules.agents.iterative_gui import IterativeGUIPlanner


class TestIterativeGUIClickRoleNormalization(unittest.TestCase):
    def decide(self, query):
        response = (
            '{"decision":"execute","task":'
            '{"intent":"browser","target":"click_element",'
            f'"query":{__import__("json").dumps(query)}' 
            '},"expected_result":"Target receives focus"}'
        )
        with patch("modules.agents.iterative_gui.ask_llm", return_value=response):
            return IterativeGUIPlanner().next_decision(
                "Search math on YouTube",
                {"remaining_goal": "Search math", "action_history": []},
                {
                    "success": True,
                    "identity_verified": True,
                    "url": "https://www.youtube.com",
                    "inputs": [{"name": "Search"}],
                },
            )

    def test_accepts_searchbox_alias_and_normalizes(self):
        result = self.decide("searchbox|Search")
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["query"], "text_input|Search")

    def test_accepts_textbox_alias(self):
        result = self.decide("textbox|Search")
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["query"], "text_input|Search")

    def test_accepts_button_alias(self):
        result = self.decide("button|Play")
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["query"], "push button|Play")

    def test_rejects_empty_label_without_guessing(self):
        result = self.decide("searchbox|")
        self.assertEqual(result["decision"], "unsupported")
        self.assertIn("label is empty", result["reason"])

    def test_rejects_unknown_role(self):
        result = self.decide("treeitem|Search")
        self.assertEqual(result["decision"], "unsupported")
        self.assertIn("Unsupported browser click role", result["reason"])


if __name__ == "__main__":
    unittest.main()
