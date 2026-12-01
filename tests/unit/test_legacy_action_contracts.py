import pytest

from modules.agents.action_validator import ActionValidator


@pytest.fixture
def validator():
    return ActionValidator()


@pytest.mark.parametrize(
    "action",
    [
        {"intent": "open_app", "target": "firefox"},
        {"intent": "open_app", "target": "sublime"},
        {"intent": "open_website", "target": "github"},
        {"intent": "open_website", "target": "youtube"},
        {"intent": "file", "target": "delete_folder", "query": "/tmp/old"},
        {"intent": "project", "target": "analyze"},
        {"intent": "mouse", "target": "move", "x": 10, "y": 20},
        {"intent": "mouse", "target": "click"},
        {"intent": "keyboard", "target": "type", "query": "hello"},
        {"intent": "keyboard", "target": "enter"},
        {"intent": "keyboard", "target": "hotkey", "query": "ctrl|l"},
        {"intent": "window", "target": "focus", "query": "Firefox"},
        {"intent": "window", "target": "close", "query": "Firefox"},
        {"intent": "window", "target": "minimize", "query": "Firefox"},
        {"intent": "window", "target": "maximize", "query": "Firefox"},
        {"intent": "window", "target": "list"},
        {"intent": "window", "target": "active"},
    ],
)
def test_supported_legacy_actions_are_valid(validator, action):
    result = validator.validate(action)
    assert result["valid"] is True, result


@pytest.mark.parametrize(
    "action",
    [
        {"intent": "open_app", "target": "unknown"},
        {"intent": "open_website", "target": "unknown"},
        {"intent": "mouse", "target": "move", "x": 10},
        {"intent": "mouse", "target": "move", "x": "left", "y": 20},
        {"intent": "keyboard", "target": "type", "query": ""},
        {"intent": "keyboard", "target": "hotkey", "query": "ctrl|"},
        {"intent": "window", "target": "close"},
        {"intent": "file", "target": "delete_folder", "query": " "},
        {"intent": "mouse", "target": "double_click"},
        {"intent": "mouse", "target": "right_click"},
    ],
)
def test_invalid_or_unsupported_legacy_actions_are_rejected(
    validator, action
):
    result = validator.validate(action)
    assert result["valid"] is False, result


def test_valid_legacy_action_can_pass_registry_guard(monkeypatch):
    import core.intent_executor as executor

    calls = []

    monkeypatch.setattr(executor, "has_capability", lambda *args: False)
    monkeypatch.setattr(executor, "open_firefox", lambda: calls.append("firefox"))
    monkeypatch.setattr(executor, "update_state", lambda *args: None)
    monkeypatch.setattr(executor, "record_execution", lambda *args: None)
    monkeypatch.setattr(executor, "record_strategy", lambda *args: None)
    monkeypatch.setattr(executor, "record_execution_time", lambda *args: None)

    result = executor.execute_intent({
        "intent": "open_app",
        "target": "firefox",
    })

    assert result["success"] is True
    assert calls == ["firefox"]
