import unittest
from unittest.mock import patch

from modules.agents.iterative_gui import IterativeGUIPlanner


GOAL = (
    'Search Google for "Boston Dynamics Atlas robot", open the Videos section, '
    'identify the third video result in the displayed order, and play that exact result.'
)


class FakeEditableNode:
    def __init__(self, value=""):
        self.value = value

    def queryEditableText(self):
        return self

    def queryText(self):
        return self

    def getText(self, start, end):
        return self.value


def observation(
    *,
    focused=True,
    identity_verified=True,
    names=("Search",),
    role="combo box",
    value="",
):
    elements = []
    for name in names:
        states = ["showing", "visible", "enabled"]
        if focused:
            states.append("focused")
        elements.append({
            "role": role,
            "name": name,
            "states": states,
            "node": FakeEditableNode(value),
        })
    return {
        "success": True,
        "identity_verified": identity_verified,
        "url": "https://www.google.com/",
        "accessibility_tree": elements,
    }


class TestExplicitSearchBootstrap(unittest.TestCase):
    def setUp(self):
        self.planner = IterativeGUIPlanner()

    def test_extracts_quoted_query_from_compound_goal(self):
        self.assertEqual(
            self.planner._extract_explicit_search_query(GOAL),
            "Boston Dynamics Atlas robot",
        )

    def test_extracts_unquoted_query_before_follow_on_action(self):
        self.assertEqual(
            self.planner._extract_explicit_search_query(
                "Search Google for Boston Dynamics Atlas robot, then open Videos"
            ),
            "Boston Dynamics Atlas robot",
        )

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_focused_google_combo_box_types_query_without_llm(self, ask_llm):
        result = self.planner.next_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            observation(focused=True),
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["intent"], "keyboard")
        self.assertEqual(result["task"]["target"], "type")
        self.assertEqual(result["task"]["query"], "Boston Dynamics Atlas robot")
        ask_llm.assert_not_called()

    @patch("modules.agents.iterative_gui.ask_llm")
    def test_unfocused_search_input_is_focused_before_typing(self, ask_llm):
        result = self.planner.next_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            observation(focused=False),
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["target"], "click_element")
        self.assertEqual(result["task"]["query"], "text_input|Search")
        ask_llm.assert_not_called()

    def test_types_after_successful_search_input_focus_click(self):
        session = {
            "remaining_goal": GOAL,
            "action_history": [{
                "task": {
                    "intent": "browser",
                    "target": "click_element",
                    "query": "text_input|Search",
                },
                "verification": {"status": "success"},
            }],
        }
        result = self.planner._focused_search_type_decision(
            GOAL, session, observation(focused=True)
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["target"], "type")
        self.assertEqual(result["task"]["query"], "Boston Dynamics Atlas robot")

    def test_submits_when_the_requested_query_is_already_in_the_search_input(self):
        result = self.planner._focused_search_type_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            observation(focused=True, value="Boston Dynamics Atlas robot"),
        )
        self.assertEqual(result["decision"], "execute")
        self.assertEqual(result["task"]["target"], "enter")
        self.assertEqual(result["task"]["query"], "Boston Dynamics Atlas robot")

    def test_refuses_to_append_when_the_search_input_contains_different_text(self):
        result = self.planner._focused_search_type_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            observation(focused=True, value="Boston Dynamics Spot robot"),
        )
        self.assertEqual(result["decision"], "unsupported")
        self.assertIn("refusing to append", result["reason"])

    def test_refuses_unreadable_search_input_value(self):
        unreadable = observation(focused=True)
        unreadable["accessibility_tree"][0]["node"] = object()
        result = self.planner._focused_search_type_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            unreadable,
        )
        self.assertEqual(result["decision"], "unsupported")

    def test_refuses_unverified_page(self):
        result = self.planner._focused_search_type_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            observation(focused=True, identity_verified=False),
        )
        self.assertIsNone(result)

    def test_refuses_multiple_focused_inputs(self):
        result = self.planner._focused_search_type_decision(
            GOAL,
            {"remaining_goal": GOAL, "action_history": []},
            observation(focused=True, names=("Search", "Search")),
        )
        self.assertEqual(result["decision"], "unsupported")

    def test_does_not_type_when_query_is_not_explicit(self):
        result = self.planner._focused_search_type_decision(
            "Open Google and find something interesting",
            {"remaining_goal": "Open Google and find something interesting", "action_history": []},
            observation(focused=True),
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
