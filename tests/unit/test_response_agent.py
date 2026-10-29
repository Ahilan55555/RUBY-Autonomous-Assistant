import unittest

from modules.agents.response_agent import ResponseAgent


class TestResponseAgent(unittest.TestCase):

    def setUp(self):
        self.agent = ResponseAgent()

    def test_unverified_search_is_not_reported_as_completed(self):
        result = {
            "success": True,
            "attempted": True,
            "executed": True,
            "verified": None,
            "status": "unverified",
            "query": "math",
        }

        response = self.agent.respond(result)

        self.assertIn("couldn't verify", response)
        self.assertNotIn("Search completed", response)
        self.assertNotIn("Task completed successfully", response)

    def test_explicit_negative_verification_is_not_reported_as_success(self):
        result = {
            "success": True,
            "verified": False,
            "query": "math",
        }

        response = self.agent.respond(result)

        self.assertIn("couldn't verify", response)
        self.assertNotIn("Search completed", response)

    def test_verified_search_preserves_existing_response(self):
        result = {
            "success": True,
            "verified": True,
            "status": "verified",
            "query": "math",
        }

        self.assertEqual(
            self.agent.respond(result),
            "Search completed for math",
        )

    def test_legacy_success_without_status_preserves_behavior(self):
        result = {
            "success": True,
            "query": "math",
        }

        self.assertEqual(
            self.agent.respond(result),
            "Search completed for math",
        )

    def test_failure_is_not_reported_as_success(self):
        result = {
            "success": False,
            "status": "failed",
            "error": "Browser navigation failed.",
        }

        self.assertEqual(
            self.agent.respond(result),
            "Browser navigation failed.",
        )

    def test_empty_result_preserves_existing_behavior(self):
        self.assertEqual(
            self.agent.respond(None),
            "I could not complete the task.",
        )


if __name__ == "__main__":
    unittest.main()
