import pytest

import core.register_capabilities
import core.bootstrap as bootstrap

from core.capability_registry_v2 import capabilities, get_capability_definition
from modules.agents.action_validator import ActionValidator


@pytest.fixture
def validator(monkeypatch):
    # Prevent memory loading and plugin initialization.
    monkeypatch.setattr(bootstrap, "load_memory", lambda: None)
    monkeypatch.setattr(bootstrap.os, "listdir", lambda _: [])

    # Avoid constructing real desktop/browser agents in this test.
    for name in (
        "BrowserSearchCapability",
        "BrowserOpenURLCapability",
        "BrowserOpenURLNewTabCapability",
        "BrowserSearchYouTubeNewTabCapability",
        "BrowserOpenNewWindowCapability",
        "ScreenCapability",
    ):
        monkeypatch.setattr(bootstrap, name, lambda: object())

    original_registry = {
        intent: dict(targets)
        for intent, targets in capabilities.items()
    }

    try:
        bootstrap.initialize_runtime()
        yield ActionValidator()
    finally:
        capabilities.clear()
        capabilities.update(original_registry)


@pytest.mark.parametrize(
    "action",
    [
        {"intent": "file", "target": "read", "query": "/tmp/a.txt"},
        {"intent": "file", "target": "create_folder", "query": "projects"},
        {"intent": "file", "target": "create_file", "query": "notes.txt"},
        {"intent": "file", "target": "list"},
        {"intent": "file", "target": "write", "query": "/tmp/a.txt|hello"},
        {"intent": "terminal", "target": "pwd"},
        {"intent": "terminal", "target": "ls"},
        {"intent": "terminal", "target": "whoami"},
        {"intent": "python", "target": "run", "query": "/tmp/test.py"},
        {"intent": "google_search", "target": None, "query": "robotics"},
        {"intent": "browser", "target": "search_google", "query": "robotics"},
        {"intent": "browser", "target": "open_url", "query": "example.com"},
        {"intent": "browser", "target": "open_url_new_tab", "query": "example.com"},
        {"intent": "browser", "target": "search_youtube_new_tab", "query": "robotics"},
        {"intent": "browser", "target": "open_new_window"},
        {"intent": "browser", "target": "search_youtube", "query": "robotics"},
        {"intent": "browser", "target": "ask_chatgpt", "query": "Explain AI"},
        {"intent": "screen", "target": "observe"},
        {"intent": "screen", "target": "scroll", "query": "down"},
        {"intent": "screen", "target": "click_text", "query": "Search"},
        {"intent": "screen", "target": "double_click_text", "query": "Downloads"},
        {"intent": "screen", "target": "right_click_text", "query": "Downloads"},
        {"intent": "screen", "target": "type_at_text", "query": "Search|robotics"},
    ],
)
def test_real_registered_contract_accepts_valid_action(validator, action):
    result = validator.validate(action)
    assert result["valid"] is True, result


def test_all_runtime_contracts_are_declared(validator):
    definitions = [
        ("file", "read"),
        ("file", "create_folder"),
        ("file", "create_file"),
        ("file", "list"),
        ("file", "write"),
        ("terminal", "pwd"),
        ("terminal", "ls"),
        ("terminal", "whoami"),
        ("python", "run"),
        ("google_search", None),
        ("browser", "search_google"),
        ("browser", "open_url"),
        ("browser", "open_url_new_tab"),
        ("browser", "search_youtube_new_tab"),
        ("browser", "open_new_window"),
        ("browser", "search_youtube"),
        ("browser", "ask_chatgpt"),
        ("screen", "observe"),
        ("screen", "scroll"),
        ("screen", "click_text"),
        ("screen", "double_click_text"),
        ("screen", "right_click_text"),
        ("screen", "type_at_text"),
    ]

    for intent, target in definitions:
        definition = get_capability_definition(intent, target)
        assert definition is not None, (intent, target)
        assert definition["parameters"] is not None, (intent, target)


def test_real_file_write_rejects_missing_path(validator):
    result = validator.validate({
        "intent": "file",
        "target": "write",
        "query": "|hello",
    })

    assert result["valid"] is False


def test_real_screen_type_rejects_missing_target(validator):
    result = validator.validate({
        "intent": "screen",
        "target": "type_at_text",
        "query": "|hello",
    })

    assert result["valid"] is False
