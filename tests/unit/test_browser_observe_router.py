import unittest

from core.browser_observe_router import is_browser_observation_request


class TestBrowserObservationRouting(unittest.TestCase):
    def test_routes_visible_video_titles_question(self):
        self.assertTrue(
            is_browser_observation_request(
                "Report the video titles visible on the page."
            )
        )

    def test_routes_current_webpage_summary(self):
        self.assertTrue(
            is_browser_observation_request("Summarize the current webpage.")
        )

    def test_routes_search_results_summary(self):
        self.assertTrue(
            is_browser_observation_request("Summarize the search results.")
        )

    def test_leaves_compound_navigation_for_classifier(self):
        self.assertFalse(
            is_browser_observation_request(
                "Open YouTube and tell me which video titles are visible."
            )
        )

    def test_does_not_route_general_how_to_question(self):
        self.assertFalse(
            is_browser_observation_request(
                "How do I add video titles to a webpage?"
            )
        )

    def test_does_not_route_general_youtube_question(self):
        self.assertFalse(
            is_browser_observation_request("Why is YouTube popular?")
        )


if __name__ == "__main__":
    unittest.main()
