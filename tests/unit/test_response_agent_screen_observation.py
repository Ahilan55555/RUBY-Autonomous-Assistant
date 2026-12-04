import unittest
from unittest.mock import Mock

from modules.agents.response_agent import ResponseAgent


class TestResponseAgentScreenObservation(unittest.TestCase):
    def test_returns_short_spoken_text_and_preserves_internal_evidence(self):
        observation = {
            "success": True,
            "source": "screen",
            "active_app": "terminal",
            "window": {"title": "Terminal - ~/ruby"},
            "visible_text": ["raw OCR text", "many internal details"],
            "elements": [{"text": "raw OCR text", "role": "text", "source": "ocr"}],
        }
        raw_output = "Full internal observation dump with evidence and uncertainties."
        result = {
            "success": True,
            "verified": True,
            "status": "verified",
            "observation": observation,
            "output": raw_output,
        }
        summarizer = Mock()
        summarizer.summarize.return_value = "Your terminal is open in the Ruby project directory."
        agent = ResponseAgent(screen_summarizer=summarizer)

        response = agent.respond(result, user_request="Observe my screen and tell me the state.")

        self.assertEqual(response, "Your terminal is open in the Ruby project directory.")
        self.assertEqual(result["spoken_response"], response)
        self.assertEqual(result["output"], raw_output)
        self.assertIs(result["observation"], observation)
        summarizer.summarize.assert_called_once_with(
            observation,
            user_request="Observe my screen and tell me the state.",
        )

    def test_non_screen_task_keeps_existing_output_behavior(self):
        result = {
            "success": True,
            "verified": True,
            "status": "verified",
            "output": "File created successfully.",
        }
        agent = ResponseAgent(screen_summarizer=Mock())
        self.assertEqual(agent.respond(result), "File created successfully.")


if __name__ == "__main__":
    unittest.main()
