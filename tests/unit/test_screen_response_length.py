import contextlib
import io
import unittest
from unittest.mock import patch

import requests
from configs.settings import OLLAMA_NUM_CTX
from modules.agents.screen_response_synthesizer import ScreenResponseSynthesizer


class FakeResponse:
    def __init__(self, text, done_reason="stop", eval_count=20, prompt_eval_count=250):
        self.payload = {
            "response": text,
            "done": True,
            "done_reason": done_reason,
            "eval_count": eval_count,
            "prompt_eval_count": prompt_eval_count,
        }

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class TestScreenResponseContextFix(unittest.TestCase):
    def setUp(self):
        self.synth = ScreenResponseSynthesizer()
        self.observation = {
            "success": True,
            "source": "screen",
            "active_app": "terminal",
            "window": {"title": "Terminal - ~/ruby"},
            "visible_text": ["31 passed", "0.43s"],
            "elements": [],
            "evidence_counts": {"accessibility": 0, "ocr": 2, "other": 0},
            "uncertainties": [],
        }

    @patch("modules.agents.screen_response_synthesizer.requests.post")
    def test_uses_configured_context_size_not_4096_clamp(self, post):
        post.return_value = FakeResponse("The Ruby terminal is open. All 31 tests passed.")
        result = self.synth.summarize(self.observation, "Tell me the screen state")
        self.assertIn("31 tests passed", result)
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["options"]["num_ctx"], int(OLLAMA_NUM_CTX))
        self.assertEqual(payload["options"]["num_predict"], 512)

    @patch("modules.agents.screen_response_synthesizer.requests.post")
    def test_unfinished_response_is_retried_and_completed(self, post):
        post.side_effect = [
            FakeResponse("The terminal is open. I can see that the window", done_reason="length"),
            FakeResponse("The terminal is open in the Ruby project directory. The latest test run passed with 31 tests."),
        ]
        result = self.synth.summarize(self.observation, "Explain the screen state")
        self.assertEqual(
            result,
            "The terminal is open in the Ruby project directory. The latest test run passed with 31 tests.",
        )
        self.assertEqual(post.call_count, 2)
        self.assertEqual(post.call_args.kwargs["json"]["options"]["num_predict"], 768)

    @patch("modules.agents.screen_response_synthesizer.requests.post")
    def test_length_stop_is_retried_even_when_first_text_has_period(self, post):
        post.side_effect = [
            FakeResponse("The page is open.", done_reason="length"),
            FakeResponse("The page is open and its title is YouTube."),
        ]
        result = self.synth.summarize(self.observation, "Describe the page")
        self.assertEqual(result, "The page is open and its title is YouTube.")
        self.assertEqual(post.call_count, 2)

    @patch("modules.agents.screen_response_synthesizer.requests.post")
    def test_retry_http_error_preserves_complete_initial_sentence(self, post):
        error_response = requests.Response()
        error_response.status_code = 400
        error_response._content = b"context window exceeded"
        http_error = requests.HTTPError("400 Client Error", response=error_response)
        post.side_effect = [
            FakeResponse("The terminal is visible. I am currently checking", done_reason="length"),
            http_error,
        ]
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured):
            result = self.synth.summarize(self.observation, "Explain the screen")
        self.assertEqual(result, "The terminal is visible.")
        self.assertIn("400", captured.getvalue())
        self.assertIn("context window exceeded", captured.getvalue())

    def test_clean_response_does_not_clip_at_old_900_character_limit(self):
        long_text = ("A detailed but complete explanation. " * 35).strip()
        self.assertGreater(len(long_text), 900)
        self.assertEqual(self.synth._clean_response(long_text), long_text)

    def test_incomplete_text_keeps_only_complete_sentences(self):
        text = "The terminal is open. The command is still"
        self.assertEqual(self.synth._complete_sentences(text), "The terminal is open.")


if __name__ == "__main__":
    unittest.main()
