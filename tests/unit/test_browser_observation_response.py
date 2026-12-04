import unittest

from modules.agents.response_agent import ResponseAgent
from modules.agents.screen_response_synthesizer import ScreenResponseSynthesizer


class FakeSummarizer:
    def __init__(self):
        self.observation = None
        self.user_request = None

    def summarize(self, observation, user_request=None):
        self.observation = observation
        self.user_request = user_request
        return "The visible video title is Example Mathematics Lesson."


class TestBrowserObservationResponse(unittest.TestCase):
    def test_response_agent_sends_browser_observation_to_summarizer(self):
        summarizer = FakeSummarizer()
        agent = ResponseAgent(screen_summarizer=summarizer)
        observation = {
            "source": "browser",
            "success": True,
            "identity_verified": True,
            "visible_text": ["Example Mathematics Lesson"],
        }
        result = {
            "success": True,
            "verified": True,
            "status": "verified",
            "observation": observation,
        }

        answer = agent.respond(
            result,
            user_request="Report the video titles visible on the page.",
        )

        self.assertIn("Example Mathematics Lesson", answer)
        self.assertIs(summarizer.observation, observation)
        self.assertEqual(
            summarizer.user_request,
            "Report the video titles visible on the page.",
        )

    def test_browser_evidence_keeps_page_metadata_and_semantic_groups(self):
        observation = {
            "source": "browser",
            "success": True,
            "url": "https://www.youtube.com/results?search_query=math",
            "page_title": "math - YouTube",
            "window_title": "math - YouTube — Mozilla Firefox",
            "window": {"title": "math - YouTube — Mozilla Firefox"},
            "active_app": "Firefox",
            "elements": [
                {"text": "Example Mathematics Lesson", "role": "link", "source": "accessibility"}
            ],
            "visible_text": ["Example Mathematics Lesson"],
            "page_text": ["Search results"],
            "headings": ["Videos"],
            "links": ["Example Mathematics Lesson"],
            "uncertainties": [],
        }

        evidence = ScreenResponseSynthesizer._build_evidence(observation)

        self.assertEqual(evidence["source"], "browser")
        self.assertEqual(evidence["page_url"], observation["url"])
        self.assertEqual(evidence["page_title"], "math - YouTube")
        self.assertIn("Example Mathematics Lesson", evidence["links"])
        self.assertIn("Search results", evidence["page_text"])


if __name__ == "__main__":
    unittest.main()
