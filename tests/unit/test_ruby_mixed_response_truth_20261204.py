import pytest
from core.router import _mixed_action_success_response, _mixed_chat_repeats_completed_gui_action


def completed_result():
    return {"status": "completed", "goal_verification": {"status": "success", "evidence": {"pause_control": True}}}


def test_capability_question_repeats_completed_video_action():
    request = "Can you play the video currently open on the browser?"
    assert _mixed_chat_repeats_completed_gui_action(request, request)


def test_summary_request_is_not_overridden():
    assert not _mixed_chat_repeats_completed_gui_action(
        "Search Google for robotics and summarize the results.",
        "Summarize the visible search results.",
    )


def test_success_message_requires_verified_playback():
    response = _mixed_action_success_response("Play the video", completed_result())
    assert response == "Done — I started playback of the video in Firefox and verified that it is playing."


def test_success_message_uses_verified_title_when_present():
    result = completed_result()
    result["goal_verification"]["evidence"]["result_name"] = "Learning Math"
    response = _mixed_action_success_response("Play the third video", result)
    assert "Learning Math" in response and "verified" in response


def test_uncertain_result_never_generates_success_message():
    result = completed_result()
    result["status"] = "uncertain"
    assert _mixed_action_success_response("Play the video", result) is None
