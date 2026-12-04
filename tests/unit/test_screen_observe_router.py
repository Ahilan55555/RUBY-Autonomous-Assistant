import pytest

from core.screen_observe_router import is_screen_observation_request


@pytest.mark.parametrize(
    "text",
    [
        "Observe my screen and tell me the state",
        "observe my screen",
        "Inspect my current screen",
        "Describe what is visible on my screen",
        "what is open on my screen?",
        "what's currently displayed in my screen?",
        "tell me what is in my screen",
        "read the visible screen content",
        "look at my screen and tell me what is there",
    ],
)
def test_explicit_screen_observation_requests_are_detected(text):
    assert is_screen_observation_request(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "What is a computer screen?",
        "How do I observe my screen in Python?",
        "Explain screen observation in computer vision",
        "Search Google for screen observation agents",
        "Hello Ruby",
        "",
    ],
)
def test_non_observation_requests_are_not_routed_to_screen(text):
    assert is_screen_observation_request(text) is False
