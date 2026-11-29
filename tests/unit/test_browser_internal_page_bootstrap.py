from unittest.mock import patch

from modules.agents.iterative_gui import IterativeGUIPlanner


def make_observation(url, *, identity=False, navigation_context=False):
    return {
        "success": True,
        "identity_verified": identity,
        "navigation_context_verified": navigation_context,
        "url": url,
    }


def test_explicit_google_search_bootstraps_from_verified_new_tab():
    goal = 'Search Google for "math"'
    result = IterativeGUIPlanner._google_search_bootstrap_decision(
        goal,
        {"remaining_goal": goal, "action_history": []},
        make_observation("about:newtab", navigation_context=True),
    )

    assert result["decision"] == "execute"
    assert result["task"]["intent"] == "browser"
    assert result["task"]["target"] == "open_url"
    assert result["task"]["query"] == "https://www.google.com"


def test_google_search_does_not_bootstrap_from_unverified_internal_page():
    goal = 'Search Google for "math"'
    result = IterativeGUIPlanner._google_search_bootstrap_decision(
        goal,
        {"remaining_goal": goal, "action_history": []},
        make_observation("about:newtab"),
    )
    assert result is None


def test_google_search_does_not_redirect_when_google_is_already_open():
    goal = 'Search Google for "math"'
    result = IterativeGUIPlanner._google_search_bootstrap_decision(
        goal,
        {"remaining_goal": goal, "action_history": []},
        make_observation("https://www.google.com/", identity=True),
    )
    assert result is None


def test_google_bootstrap_does_not_run_for_non_google_goal():
    goal = 'Search YouTube for "math"'
    result = IterativeGUIPlanner._google_search_bootstrap_decision(
        goal,
        {"remaining_goal": goal, "action_history": []},
        make_observation("about:newtab", navigation_context=True),
    )
    assert result is None


def test_next_decision_bootstraps_google_before_calling_the_llm():
    goal = 'Search Google for "math"'
    session = {"remaining_goal": goal, "action_history": []}
    observation = make_observation("about:newtab", navigation_context=True)

    with patch("modules.agents.iterative_gui.ask_llm") as ask_llm:
        result = IterativeGUIPlanner().next_decision(
            goal, session, observation
        )

    assert result["decision"] == "execute"
    assert result["task"]["target"] == "open_url"
    assert result["task"]["query"] == "https://www.google.com"
    ask_llm.assert_not_called()
