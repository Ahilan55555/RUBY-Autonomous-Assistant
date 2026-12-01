import json
import unittest
from unittest.mock import patch

from modules.agents.llm_planner import LLMPlanner


class TestPlannerCompoundWorkflows(unittest.TestCase):

    def setUp(self):
        self.planner = LLMPlanner()

        self.steps = [
            (
                "Show my current working directory",
                "terminal", "pwd", None
            ),
            (
                "Open github.com in a new tab",
                "browser", "open_url_new_tab", "github.com"
            ),
            (
                "List files in the current directory",
                "terminal", "ls", None
            ),
            (
                "Show the logged-in username",
                "terminal", "whoami", None
            ),
            (
                "Read notes.txt",
                "file", "read", "notes.txt"
            ),
            (
                "Create a folder named Research",
                "file", "create_folder", "Research"
            ),
            (
                "Create Research/plan.txt",
                "file", "create_file", "Research/plan.txt"
            ),
            (
                "Write Research plan into Research/plan.txt",
                "file", "write",
                "Research/plan.txt|Research plan"
            ),
            (
                "Create Research/results.txt",
                "file", "create_file", "Research/results.txt"
            ),
            (
                "Write Baseline results into Research/results.txt",
                "file", "write",
                "Research/results.txt|Baseline results"
            ),
            (
                "Create Research/references.txt",
                "file", "create_file", "Research/references.txt"
            ),
            (
                "Write Related work into Research/references.txt",
                "file", "write",
                "Research/references.txt|Related work"
            ),
            (
                "Search Google for desktop automation agents",
                "browser", "search_google",
                "desktop automation agents"
            ),
            (
                "Search YouTube for GUI automation tutorials in a new tab",
                "browser", "search_youtube_new_tab",
                "GUI automation tutorials"
            ),
            (
                "Ask ChatGPT to explain desktop AI agents",
                "browser", "ask_chatgpt",
                "explain desktop AI agents"
            ),
            (
                "Scroll down the current screen",
                "screen", "scroll", "down"
            ),
            (
                "Click the visible text Search",
                "screen", "click_text", "Search"
            ),
            (
                "Type workflow into the visible Search field",
                "screen", "type_at_text", "Search|workflow"
            ),
            (
                "Double-click the visible file report.txt",
                "screen", "double_click_text", "report.txt"
            ),
            (
                "Right-click the visible Downloads folder",
                "screen", "right_click_text", "Downloads"
            ),
            (
                "Run scripts/check.py using Python",
                "python", "run", "scripts/check.py"
            ),
            (
                "Read config.py",
                "file", "read", "config.py"
            ),
            (
                "Show my current working directory again",
                "terminal", "pwd", None
            ),
            (
                "Show the logged-in username again",
                "terminal", "whoami", None
            ),
            (
                "Read Research/plan.txt",
                "file", "read", "Research/plan.txt"
            ),
        ]

        self.capabilities = [
            {
                "intent": intent,
                "target": target,
                "purpose": f"Test capability for {intent}/{target}.",
                "limitations": "Test-only capability.",
            }
            for _, intent, target, _ in self.steps
        ]

        self.available = {
            (item["intent"], item["target"])
            for item in self.capabilities
        }

        self.registry_patches = [
            patch(
                "modules.agents.llm_planner.planner_capabilities",
                return_value=self.capabilities,
            ),
            patch(
                "modules.agents.llm_planner.has_capability",
                side_effect=lambda intent, target=None:
                    (intent, target) in self.available,
            ),
        ]

        for mocked in self.registry_patches:
            mocked.start()
            self.addCleanup(mocked.stop)

        # Isolate routing behaviour from semantic-validator internals.
        self.semantic_patch = patch.object(
            self.planner,
            "_validate_plan_semantics",
            side_effect=lambda **kwargs: {
                "valid": True,
                "tasks": kwargs["tasks_data"],
            },
        )

        self.semantic_patch.start()
        self.addCleanup(self.semantic_patch.stop)

        self.llm_patch = patch(
            "modules.agents.llm_planner.ask_llm",
            return_value="{}",
        )

        self.mock_ask_llm = self.llm_patch.start()
        self.addCleanup(self.llm_patch.stop)

    def make_goal_and_response(self, length):
        selected = self.steps[:length]

        goal = (
            "Perform the following actions in exactly this order: "
            + " ".join(
                f"{index}. {step[0]}."
                for index, step in enumerate(selected, start=1)
            )
        )

        tasks = []

        for _, intent, target, query in selected:
            task = {
                "intent": intent,
                "target": target,
            }

            if query is not None:
                task["query"] = query

            tasks.append(task)

        response = json.dumps({
            "status": "plan",
            "goal": goal,
            "tasks": tasks,
        })

        return goal, response, selected

    def assert_plan_matches(self, plan, selected):
        self.assertIsNotNone(plan)
        self.assertEqual(len(plan.tasks), len(selected))

        for actual, expected in zip(plan.tasks, selected):
            _, intent, target, query = expected

            self.assertEqual(actual.intent, intent)
            self.assertEqual(actual.target, target)
            self.assertEqual(actual.query, query or "")

    def test_compound_workflows_use_llm(self):
        lengths = [2, 5, 15, 25]

        for length in lengths:
            with self.subTest(workflow_length=length):
                goal, response, selected = (
                    self.make_goal_and_response(length)
                )

                self.mock_ask_llm.reset_mock()
                self.mock_ask_llm.return_value = response

                plan = self.planner.plan(
                    goal,
                    context={"test": True},
                )

                # Compound requests must not be intercepted
                # by a single-action deterministic shortcut.
                self.mock_ask_llm.assert_called_once()

                self.assert_plan_matches(plan, selected)
    def test_natural_language_compound_new_tab_request_uses_llm(self):
        goal = (
            "Open github.com in a new tab "
            "and then scroll down the current screen"
        )

        response = json.dumps({
            "status": "plan",
            "goal": goal,
            "tasks": [
                {
                    "intent": "browser",
                    "target": "open_url_new_tab",
                    "query": "github.com",
                },
                {
                    "intent": "screen",
                    "target": "scroll",
                    "query": "down",
                },
            ],
        })

        self.mock_ask_llm.reset_mock()
        self.mock_ask_llm.return_value = response

        plan = self.planner.plan(
            goal,
            context={"test": True},
        )

        self.mock_ask_llm.assert_called_once()

        self.assert_plan_matches(
            plan,
            [
                ("Open github.com in a new tab",
                 "browser", "open_url_new_tab", "github.com"),
                ("Scroll down the current screen",
                 "screen", "scroll", "down"),
            ],
        )
    def test_simple_new_tab_request_remains_deterministic(self):
        self.mock_ask_llm.reset_mock()

        plan = self.planner.plan(
            "Open github.com in a new tab",
            context={"test": True},
        )

        self.assertIsNotNone(plan)
        self.assertEqual(len(plan.tasks), 1)

        task = plan.tasks[0]

        self.assertEqual(task.intent, "browser")
        self.assertEqual(task.target, "open_url_new_tab")
        self.assertEqual(task.query, "github.com")

        # Simple new-tab requests should still bypass the LLM.
        self.mock_ask_llm.assert_not_called()


if __name__ == "__main__":
    unittest.main()
