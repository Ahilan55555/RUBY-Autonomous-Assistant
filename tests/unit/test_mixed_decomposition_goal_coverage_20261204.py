import pytest

from core.router import _mixed_decomposition_drops_gui_objectives


FULL_GOAL = (
    "Open Google, search for math, go to the Videos section, "
    "and play the third video."
)


def test_rejects_decomposition_that_keeps_only_open_google():
    # The chat fragment is declarative, not imperative; objective coverage catches it.
    assert _mixed_decomposition_drops_gui_objectives(
        FULL_GOAL,
        "Open Google",
    ) is True


def test_rejects_decomposition_that_drops_video_filter_and_playback():
    assert _mixed_decomposition_drops_gui_objectives(
        FULL_GOAL,
        "Search Google for math",
    ) is True


def test_accepts_command_that_preserves_all_browser_objectives():
    command = (
        "Open Google, search for math, go to the Videos section, "
        "and play the third video."
    )
    assert _mixed_decomposition_drops_gui_objectives(FULL_GOAL, command) is False


def test_allows_true_search_then_summary_mixed_request():
    original = "Search Google for robotics and summarize the results."
    command = "Search Google for robotics"
    assert _mixed_decomposition_drops_gui_objectives(original, command) is False


def test_allows_open_youtube_then_report_visible_titles():
    original = "Open YouTube and tell me which video titles are visible."
    command = "Open YouTube"
    assert _mixed_decomposition_drops_gui_objectives(original, command) is False


def test_detects_missing_search_query_even_when_search_word_is_present():
    original = "Search Google for robotics, open Videos, and play the second video."
    command = "Search Google for AI robotics"
    assert _mixed_decomposition_drops_gui_objectives(original, command) is True


def test_detects_wrong_video_ordinal():
    original = "Search Google for math and play the third video."
    command = "Search Google for math and play the second video."
    assert _mixed_decomposition_drops_gui_objectives(original, command) is True
