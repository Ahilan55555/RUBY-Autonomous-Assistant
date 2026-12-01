import unittest
import json
from unittest.mock import patch

from modules.agents.llm_planner import LLMPlanner


class TestBrowserSearchPlanner(unittest.TestCase):

    def setUp(self):
        self.planner = LLMPlanner()

        self.capabilities = [
            {
                "intent": "browser",
                "target": "search_google",
            },
            {
                "intent": "browser",
                "target": "search_youtube",
            },
            {
                "intent": "browser",
                "target": "search_youtube_new_tab",
            },
            {
                "intent": "browser",
                "target": "open_url_new_tab",
            },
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

    def test_google_search_selects_google(self):
        item = {
            "intent": "browser",
            "target": "search_youtube",
            "query": "robotics",
        }

        corrected = self.planner._correct_capability_selection(
            item=item,
            goal="Search robotics on Google",
            runtime_capabilities=self.capabilities,
        )

        self.assertIsNotNone(corrected)
        self.assertEqual(corrected["target"], "search_google")
        self.assertEqual(corrected["query"], "robotics")

    def test_youtube_search_selects_youtube(self):
        item = {
            "intent": "browser",
            "target": "search_google",
            "query": "robotics",
        }

        corrected = self.planner._correct_capability_selection(
            item=item,
            goal="Search robotics on YouTube",
            runtime_capabilities=self.capabilities,
        )

        self.assertIsNotNone(corrected)
        self.assertEqual(corrected["target"], "search_youtube")

    def test_search_without_engine_defaults_to_google(self):
        self.assertTrue(
            self.planner._goal_action_consistent(
                goal="Search robotics",
                intent="browser",
                target="search_google",
                query="robotics",
            )
        )

        self.assertFalse(
            self.planner._goal_action_consistent(
                goal="Search robotics",
                intent="browser",
                target="search_youtube",
                query="robotics",
            )
        )

    def test_youtube_new_tab_selects_correct_capability(self):
        plan = self.planner.plan(
            "Search robotics on YouTube in a new tab",
            context={"test": True},
        )

        self.assertIsNotNone(plan)
        self.assertEqual(len(plan.tasks), 1)

        task = plan.tasks[0]

        self.assertEqual(task.intent, "browser")
        self.assertEqual(task.target, "search_youtube_new_tab")
        self.assertEqual(task.query, "robotics")

    def test_open_website_new_tab_selects_url_capability(self):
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

    def test_google_search_new_tab_is_not_misrouted(self):
        plan = self.planner.plan(
            "Search robotics on Google in a new tab",
            context={"test": True},
        )

        # Google-new-tab is not currently a registered capability.
        # The planner must not substitute URL opening.
        self.assertIsNone(plan)

    def test_missing_youtube_new_tab_capability_is_rejected(self):
        self.available.remove(
            ("browser", "search_youtube_new_tab")
        )

        plan = self.planner.plan(
            "Search robotics on YouTube in a new tab",
            context={"test": True},
        )

        self.assertIsNone(plan)


if __name__ == "__main__":
    unittest.main()
