import unittest
from unittest.mock import patch

from modules.agents.llm_planner import LLMPlanner


class TestPlannerArgumentValidation(unittest.TestCase):

    def setUp(self):
        self.planner = LLMPlanner()

    @patch(
        "modules.agents.llm_planner.has_capability",
        return_value=True,
    )
    def test_rejects_missing_file_arguments(self, mock_capability):
        targets = [
            "create_folder",
            "read",
            "create_file",
        ]

        for target in targets:
            for query in ("", "   "):
                with self.subTest(target=target, query=query):
                    task = self.planner._validate_task({
                        "intent": "file",
                        "target": target,
                        "query": query,
                    })

                    self.assertIsNone(task)

    @patch(
        "modules.agents.llm_planner.has_capability",
        return_value=True,
    )
    def test_preserves_valid_file_arguments(self, mock_capability):
        cases = [
            ("create_folder", "Research"),
            ("read", "Research/notes.txt"),
            ("create_file", "Research/results.txt"),
        ]

        for target, query in cases:
            with self.subTest(target=target):
                task = self.planner._validate_task({
                    "intent": "file",
                    "target": target,
                    "query": query,
                })

                self.assertIsNotNone(task)
                self.assertEqual(task.query, query)


if __name__ == "__main__":
    unittest.main()
