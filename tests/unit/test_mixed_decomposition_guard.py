import pytest

from modules.llm.classifier_client import mixed_chat_contains_environment_action


@pytest.mark.parametrize(
    "text",
    [
        "Play the third video.",
        "Then click the second result.",
        "And open the selected result.",
        "Summarize the results and play the third video.",
        "Report the visible titles, then scroll down.",
    ],
)
def test_mixed_chat_fragment_with_remaining_ui_action_is_detected(text):
    assert mixed_chat_contains_environment_action(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "Summarize the search results.",
        "Report the video titles visible on the page.",
        "Explain what the page is about.",
        "Tell me why open-source projects are useful.",
        "Describe the visible videos.",
    ],
)
def test_mixed_chat_fragment_with_only_response_request_is_allowed(text):
    assert mixed_chat_contains_environment_action(text) is False


def test_empty_or_non_string_chat_fragment_is_not_an_action():
    assert mixed_chat_contains_environment_action("") is False
    assert mixed_chat_contains_environment_action(None) is False
