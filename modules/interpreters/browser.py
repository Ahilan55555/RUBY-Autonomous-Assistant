from urllib.parse import urlparse

from core.browser_states import BrowserState
from core.interpretation import Interpretation
from modules.interpreters.base import Interpreter


class BrowserInterpreter(Interpreter):

    def interpret(self, observation):
        visible_text = " ".join(
            str(item) for item in (observation.visible_text or [])
        ).lower()

        page_title = str(
            getattr(observation, "page_title", "") or ""
        ).lower()

        window_title = str(
            getattr(observation, "window_title", "") or ""
        ).lower()

        title = page_title or window_title

        state = BrowserState.UNKNOWN
        reason = "Unknown browser state."
        confidence = 0.50
        success = observation.success

        # 1. Prefer the URL when it is available.
        if observation.url:
            url = observation.url.strip().lower()

            if not url.startswith(("http://", "https://")):
                url = "https://" + url

            parsed_url = urlparse(url)
            hostname = parsed_url.hostname or ""
            path = parsed_url.path.lower()

            if hostname == "google.com" or hostname.endswith(".google.com"):
                if path.startswith("/search"):
                    state = BrowserState.SEARCH_RESULTS
                    reason = "Google search results detected from URL."
                    confidence = 0.98
                else:
                    state = BrowserState.GOOGLE_HOME
                    reason = "Google page detected from URL."
                    confidence = 0.95

            elif hostname == "youtube.com" or hostname.endswith(".youtube.com"):
                if path.startswith("/results"):
                    state = BrowserState.SEARCH_RESULTS
                    reason = "YouTube search results detected from URL."
                    confidence = 0.98
                else:
                    state = BrowserState.YOUTUBE_HOME
                    reason = "YouTube page detected from URL."
                    confidence = 0.95

            elif hostname == "chatgpt.com" or hostname.endswith(".chatgpt.com"):
                state = BrowserState.CHATGPT_HOME
                reason = "ChatGPT page detected from URL."
                confidence = 0.95

        # 2. Fall back to the browser title and page content.
        # Do this only when URL-based detection could not identify the state.
        if state == BrowserState.UNKNOWN:

            google_results_title = (
                "google search" in title
                and "mozilla firefox" in title
            )

            google_results_content = (
                "search results" in visible_text
                and (
                    "ai overview" in visible_text
                    or "web results" in visible_text
                    or "people also ask" in visible_text
                )
            )

            if google_results_title and google_results_content:
                state = BrowserState.SEARCH_RESULTS
                reason = (
                    "Google search results detected from browser title "
                    "and visible page content; URL unavailable."
                )
                confidence = 0.90

            elif (
                "google" in title
                and "mozilla firefox" in title
                and not google_results_title
            ):
                state = BrowserState.GOOGLE_HOME
                reason = "Google page detected from browser title."
                confidence = 0.75

            elif (
                "youtube" in title
                and "mozilla firefox" in title
                and (
                    "/results" in visible_text
                    or "search results" in visible_text
                )
            ):
                state = BrowserState.SEARCH_RESULTS
                reason = (
                    "Possible YouTube search results detected from "
                    "browser title and visible content."
                )
                confidence = 0.75

            elif (
                "youtube" in title
                and "mozilla firefox" in title
            ):
                state = BrowserState.YOUTUBE_HOME
                reason = "YouTube page detected from browser title."
                confidence = 0.75

            elif "chatgpt" in title:
                state = BrowserState.CHATGPT_HOME
                reason = "ChatGPT page detected from browser title."
                confidence = 0.75

        print("\n========== BROWSER INTERPRETATION ==========")
        print("URL:", repr(observation.url))
        print("Title:", repr(title))
        print("State:", state)
        print("Reason:", reason)
        print("Confidence:", confidence)
        print("Observation success:", success)
        print("============================================\n")

        return Interpretation(
            success=success,
            confidence=confidence,
            state=state,
            reason=reason,
            observation=observation,
        )
