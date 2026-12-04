from unittest.mock import patch
from modules.agents.goal_execution_controller import GoalExecutionController
from modules.agents.iterative_gui import BrowserStepVerifier

GOOGLE = {"success": True, "identity_verified": True, "url": "https://www.google.com/search?q=math&udm=vids"}
YOUTUBE = {"success": True, "identity_verified": True, "url": "https://www.youtube.com/watch?v=abc123"}
TASK = {"intent": "browser", "target": "click_element", "query": "link|Third video", "result_ordinal": 3, "result_href": "https://www.youtube.com/watch?v=abc123"}


def controller_with(observations):
    controller = GoalExecutionController.__new__(GoalExecutionController)
    controller.verifier = BrowserStepVerifier()
    items = list(observations)
    calls = {"count": 0}
    def observe():
        calls["count"] += 1
        return items.pop(0) if items else None
    controller._observe = observe
    return controller, calls


def test_reobserves_until_exact_selected_destination_appears():
    controller, calls = controller_with([YOUTUBE])
    with patch("modules.agents.goal_execution_controller.time.sleep"):
        actual = controller._wait_for_numbered_video_navigation(TASK, GOOGLE, {"success": True})
    assert actual == YOUTUBE and calls["count"] == 1


def test_skips_wait_when_destination_is_already_visible():
    controller, calls = controller_with([YOUTUBE])
    with patch("modules.agents.goal_execution_controller.time.sleep"):
        actual = controller._wait_for_numbered_video_navigation(TASK, YOUTUBE, {"success": True})
    assert actual == YOUTUBE and calls["count"] == 0


def test_wait_is_bounded_when_selected_destination_never_appears():
    stale = dict(GOOGLE, url="https://www.google.com/search?q=math&udm=vids&page=2")
    controller, calls = controller_with([GOOGLE, stale, GOOGLE, stale])
    with patch("modules.agents.goal_execution_controller.time.sleep"):
        actual = controller._wait_for_numbered_video_navigation(TASK, GOOGLE, {"success": True})
    assert actual == stale and calls["count"] == 4


def test_never_waits_or_reclicks_after_executor_failure():
    controller, calls = controller_with([YOUTUBE])
    with patch("modules.agents.goal_execution_controller.time.sleep"):
        actual = controller._wait_for_numbered_video_navigation(TASK, GOOGLE, {"success": False})
    assert actual == GOOGLE and calls["count"] == 0
