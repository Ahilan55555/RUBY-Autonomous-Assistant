"""Regression tests for punctuation-insensitive fixed-command dispatch."""

import pytest

from core import router


@pytest.mark.parametrize(
    "utterance",
    [
        "Open Firefox",
        "Open Firefox.",
        "OPEN FIREFOX!",
        "open firefox?",
        "Open Firefox!!!",
    ],
)
@pytest.mark.asyncio
async def test_fixed_firefox_command_uses_existing_handler_with_sentence_punctuation(
    monkeypatch, utterance
):
    captured = {}
    saved_commands = []
    stored_experiences = []
    logged_actions = []

    async def capture_event(event, collect_result=False):
        captured["event"] = event
        captured["collect_result"] = collect_result
        return {"status": "queued_for_test"}

    monkeypatch.setattr(router, "classify", lambda _text: "COMMAND")
    monkeypatch.setattr(
        router.conversation_manager, "has_pending", lambda: False
    )
    monkeypatch.setattr(router, "save_command", saved_commands.append)
    monkeypatch.setattr(router, "store_experience", stored_experiences.append)
    monkeypatch.setattr(router, "log_action", logged_actions.append)
    monkeypatch.setattr(router, "should_use_iterative_gui_goal", lambda *_args: False)
    monkeypatch.setattr(router, "_enqueue_command_event", capture_event)
    monkeypatch.setattr(
        router,
        "AdaptivePlanner",
        lambda: pytest.fail("A fixed Firefox command must not reach AdaptivePlanner"),
    )

    result = await router.handle_command(utterance)

    assert result == {"status": "queued_for_test"}
    assert captured["event"]["type"] == "fixed_command"
    assert captured["event"]["command"] == "open firefox"
    assert captured["event"]["handler"] is router.COMMANDS["open firefox"]
    assert captured["collect_result"] is False

    # Normalize only the dispatch key; preserve the user's original input.
    assert saved_commands == [utterance]
    assert stored_experiences == [utterance]
    assert logged_actions == ["open firefox"]
