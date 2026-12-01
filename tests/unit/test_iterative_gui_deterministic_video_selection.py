from unittest.mock import patch

from modules.agents.iterative_gui import IterativeGUIPlanner


def _video_link(name, video_id, x):
    return {
        "role": "link",
        "name": name,
        "href": f"https://www.youtube.com/shorts/{video_id}",
        "states": ["showing", "visible", "enabled"],
        "bounds": {"x": x, "y": 200},
    }


def _results_observation(links, *, identity_verified=True):
    return {
        "success": True,
        "identity_verified": identity_verified,
        "navigation_context_verified": False,
        "url": "https://www.youtube.com/results?search_query=math",
        "accessibility_tree": links,
    }


def test_third_visible_video_is_selected_without_calling_llm():
    goal = "Open YouTube, search for math, and play the third video."
    observation = _results_observation([
        _video_link("First math video", "video-one", 100),
        _video_link("Second math video", "video-two", 300),
        _video_link("Third math video", "video-three", 500),
    ])
    session = {"remaining_goal": goal, "action_history": []}

    with patch(
        "modules.agents.iterative_gui.ask_llm",
        side_effect=AssertionError("LLM should not choose an already identified ordinal result"),
    ) as llm:
        result = IterativeGUIPlanner().next_decision(goal, session, observation)

    llm.assert_not_called()
    assert result["decision"] == "execute"
    assert result["task"]["intent"] == "browser"
    assert result["task"]["target"] == "click_element"
    assert result["task"]["query"] == "link|Third math video"
    assert result["task"]["result_ordinal"] == 3
    assert result["task"]["result_href"].endswith("/shorts/video-three")


def test_insufficient_visible_video_candidates_still_scrolls_safely():
    goal = "Open YouTube, search for math, and play the third video."
    observation = _results_observation([
        _video_link("First math video", "video-one", 100),
        _video_link("Second math video", "video-two", 300),
    ])
    session = {"remaining_goal": goal, "action_history": []}

    with patch(
        "modules.agents.iterative_gui.ask_llm",
        side_effect=AssertionError("LLM should not be called when the ordinal result is not visible"),
    ) as llm:
        result = IterativeGUIPlanner().next_decision(goal, session, observation)

    llm.assert_not_called()
    assert result["decision"] == "execute"
    assert result["task"]["intent"] == "screen"
    assert result["task"]["target"] == "scroll"
    assert result["task"]["query"] == "down"


def test_duplicate_video_labels_fail_closed():
    goal = "Open YouTube, search for math, and play the third video."
    observation = _results_observation([
        _video_link("First math video", "video-one", 100),
        _video_link("Duplicate title", "video-two", 300),
        _video_link("Duplicate title", "video-three", 500),
    ])
    session = {"remaining_goal": goal, "action_history": []}

    with patch(
        "modules.agents.iterative_gui.ask_llm",
        side_effect=AssertionError("LLM should not bypass ambiguous result labels"),
    ) as llm:
        result = IterativeGUIPlanner().next_decision(goal, session, observation)

    llm.assert_not_called()
    assert result["decision"] == "unsupported"
    assert "duplicated" in result["reason"]


def test_video_selection_requires_verified_website_identity():
    goal = "Open YouTube, search for math, and play the third video."
    observation = _results_observation([
        _video_link("First math video", "video-one", 100),
        _video_link("Second math video", "video-two", 300),
        _video_link("Third math video", "video-three", 500),
    ], identity_verified=False)
    session = {"remaining_goal": goal, "action_history": []}

    with patch(
        "modules.agents.iterative_gui.ask_llm",
        side_effect=AssertionError("LLM should not be asked to act on an unverified page"),
    ) as llm:
        result = IterativeGUIPlanner().next_decision(goal, session, observation)

    llm.assert_not_called()
    assert result["decision"] == "unsupported"
    assert "identity" in result["reason"].casefold()
