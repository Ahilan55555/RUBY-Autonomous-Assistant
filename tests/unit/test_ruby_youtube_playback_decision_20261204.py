from modules.agents.iterative_gui import IterativeGUIPlanner, BrowserStepVerifier
from unittest.mock import patch


GOAL = "Open Google, search for math, go to the Videos section, and play the third video"
VIDEO_URL = "https://www.youtube.com/watch?v=abc123xyz00"


def button(name, *, states=None, bounds=None):
    return {
        "role": "push button",
        "name": name,
        "states": states if states is not None else ["showing", "visible", "enabled"],
        "bounds": bounds or {"x": 20, "y": 30, "width": 40, "height": 40},
    }


def make_observation(*buttons, url=VIDEO_URL, identity=True):
    return {
        "success": True,
        "identity_verified": identity,
        "url": url,
        "accessibility_tree": list(buttons),
        "buttons": [item["name"] for item in buttons],
    }


def make_session(url=VIDEO_URL):
    selected = {
        "task": {
            "intent": "browser",
            "target": "click_element",
            "result_ordinal": 3,
            "result_name": "Learning Math",
            "result_href": url,
        },
        "verification": {"status": "success"},
    }
    enter_record = {
        "task": {"intent": "keyboard", "target": "enter", "query": "math"},
        "verification": {"status": "success"},
    }
    return {
        "remaining_goal": GOAL,
        "completed_steps": [selected],
        "action_history": [enter_record, selected],
    }


def test_paused_video_returns_deterministic_play_click_preferring_keyboard_label():
    observation = make_observation(
        button("Play"),
        button("Play (k)", bounds={"x": 90, "y": 200, "width": 40, "height": 40}),
    )
    decision = IterativeGUIPlanner._youtube_playback_decision(
        GOAL, make_session(), observation
    )
    assert decision["decision"] == "execute", decision
    assert decision["task"]["intent"] == "browser"
    assert decision["task"]["target"] == "click_element"
    assert decision["task"]["query"] == "push button|Play (k)"


def test_already_playing_video_returns_goal_complete_without_click():
    observation = make_observation(button("Pause (k)"))
    decision = IterativeGUIPlanner._youtube_playback_decision(
        GOAL, make_session(), observation
    )
    assert decision["decision"] == "goal_complete", decision


def test_non_playback_goal_does_not_create_play_action():
    decision = IterativeGUIPlanner._youtube_playback_decision(
        "Open the third video", make_session(), make_observation(button("Play (k)"))
    )
    assert decision is None


def test_non_youtube_or_non_video_page_does_not_create_play_action():
    observation = make_observation(
        button("Play (k)"), url="https://www.google.com/search?q=math"
    )
    assert IterativeGUIPlanner._youtube_playback_decision(GOAL, make_session(), observation) is None


def test_unverified_youtube_page_is_not_interacted_with():
    decision = IterativeGUIPlanner._youtube_playback_decision(
        GOAL, make_session(), make_observation(button("Play (k)"), identity=False)
    )
    assert decision["decision"] == "unsupported", decision


def test_numbered_playback_requires_verified_selected_result_destination():
    session = {"remaining_goal": GOAL, "completed_steps": [], "action_history": []}
    decision = IterativeGUIPlanner._youtube_playback_decision(
        GOAL, session, make_observation(button("Play (k)"))
    )
    assert decision["decision"] == "unsupported", decision


def test_multiple_play_controls_of_same_preferred_label_are_rejected():
    observation = make_observation(
        button("Play (k)", bounds={"x": 10, "y": 20, "width": 40, "height": 40}),
        button("Play (k)", bounds={"x": 90, "y": 20, "width": 40, "height": 40}),
    )
    decision = IterativeGUIPlanner._youtube_playback_decision(
        GOAL, make_session(), observation
    )
    assert decision["decision"] == "unsupported", decision


def test_hidden_or_disabled_play_control_is_not_clicked():
    observation = make_observation(
        button("Play (k)", states=["visible", "enabled"])
    )
    decision = IterativeGUIPlanner._youtube_playback_decision(
        GOAL, make_session(), observation
    )
    assert decision["decision"] == "unsupported", decision


def test_existing_browser_verifier_accepts_pause_after_play_click():
    verifier = BrowserStepVerifier()
    before = make_observation(button("Play (k)"))
    after = make_observation(button("Pause (k)"))
    task = {
        "intent": "browser",
        "target": "click_element",
        "query": "push button|Play (k)",
    }
    result = verifier.verify_action(task, before, after, {"success": True})
    assert result["status"] == "success", result
    goal_result = verifier.verify_goal(GOAL, after, make_session())
    assert goal_result["status"] == "success", goal_result


def test_next_decision_uses_playback_path_before_calling_llm():
    observation = make_observation(button("Play (k)"))
    session = make_session()
    # Prevent the LLM from being called: the deterministic player action must win.
    with patch("modules.agents.iterative_gui.ask_llm", side_effect=AssertionError("LLM should not be called")):
        decision = IterativeGUIPlanner().next_decision(GOAL, session, observation)
    assert decision["decision"] == "execute", decision
    assert decision["task"]["query"] == "push button|Play (k)"
