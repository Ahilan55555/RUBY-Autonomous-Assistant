import asyncio
import json

import pytest

from modules.llm import classifier_client
from core import router
from core import event_queue as event_queue_module


class FakeResponse:
    def __init__(self, response):
        self._response = response

    def json(self):
        return {"response": self._response}


def test_classifier_uses_dedicated_llama_model_and_returns_label(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout=None):
        captured["payload"] = json
        captured["timeout"] = timeout
        return FakeResponse("COMMAND")

    monkeypatch.setattr(classifier_client.requests, "post", fake_post)
    assert classifier_client.classify("Open Firefox") == "COMMAND"
    assert captured["payload"]["model"] == "llama3.2:3b"
    assert captured["timeout"] == 30


def test_classifier_rejects_unknown_labels(monkeypatch):
    monkeypatch.setattr(
        classifier_client.requests,
        "post",
        lambda url, json, timeout=None: FakeResponse("Maybe command"),
    )
    with pytest.raises(ValueError):
        classifier_client.classify("Do something")


def test_mixed_decomposition_requires_two_nonempty_segments(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout=None):
        captured["payload"] = json
        return FakeResponse('{"command":"Search Google for robotics","chat":"Summarize the results"}')

    monkeypatch.setattr(classifier_client.requests, "post", fake_post)
    parts = classifier_client.decompose_mixed("Search Google for robotics and summarize the results")
    assert parts == {
        "command": "Search Google for robotics",
        "chat": "Summarize the results",
    }
    assert captured["payload"]["format"]["type"] == "object"


def test_mixed_decomposition_rejects_empty_action(monkeypatch):
    monkeypatch.setattr(
        classifier_client.requests,
        "post",
        lambda url, json, timeout=None: FakeResponse('{"command":" ","chat":"Explain it"}'),
    )
    with pytest.raises(ValueError):
        classifier_client.decompose_mixed("Do something and explain it")


@pytest.mark.asyncio
async def test_chat_request_bypasses_planner_and_command_history(monkeypatch):
    monkeypatch.setattr(router, "classify", lambda text: "CHAT")
    monkeypatch.setattr(router.conversation_manager, "has_pending", lambda: False)
    monkeypatch.setattr(router.chat_agent, "reply", lambda text: "Robotics is an engineering field.")
    monkeypatch.setattr(router, "save_command", lambda text: pytest.fail("Chat should not enter command history"))
    monkeypatch.setattr(router, "store_experience", lambda text: pytest.fail("Chat should not enter command experience"))
    monkeypatch.setattr(router, "AdaptivePlanner", lambda: pytest.fail("Chat must bypass planner"))
    monkeypatch.setattr(router.threading, "Thread", lambda **kwargs: type("T", (), {"start": lambda self: None})())

    result = await router.handle_command("What is robotics?")
    assert result["status"] == "chat"
    assert "Robotics" in result["response"]


@pytest.mark.asyncio
async def test_classifier_error_fails_closed_without_planning(monkeypatch):
    def fail_classifier(_text):
        raise RuntimeError("Ollama unavailable")

    monkeypatch.setattr(router, "classify", fail_classifier)
    monkeypatch.setattr(router.conversation_manager, "has_pending", lambda: False)
    monkeypatch.setattr(router, "AdaptivePlanner", lambda: pytest.fail("Must not plan after classifier failure"))
    monkeypatch.setattr(router.threading, "Thread", lambda **kwargs: type("T", (), {"start": lambda self: None})())

    result = await router.handle_command("Search Google for robotics")
    assert result["status"] == "classification_error"


@pytest.mark.asyncio
async def test_mixed_request_runs_action_before_chat_and_passes_result(monkeypatch):
    calls = []
    execution_evidence = {"status": "completed_with_returned_results", "results": [{"success": True, "verified": True}]}

    async def fake_handle_command(command, _internal=False, _collect_execution_result=False):
        calls.append(("action", command, _internal, _collect_execution_result))
        return execution_evidence

    def fake_reply(text, extra_context=None):
        calls.append(("chat", text, extra_context))
        assert extra_context["action_result"] == execution_evidence
        return "The results show that robotics is a broad field."

    monkeypatch.setattr(router, "handle_command", fake_handle_command)
    monkeypatch.setattr(router.chat_agent, "reply", fake_reply)
    monkeypatch.setattr(router.threading, "Thread", lambda **kwargs: type("T", (), {"start": lambda self: None})())

    result = await router._run_mixed_request(
        "Search Google for robotics and summarize the results",
        "Search Google for robotics",
        "Summarize the results",
    )

    assert calls[0][0] == "action"
    assert calls[1][0] == "chat"
    assert result["status"] == "mixed_completed"

@pytest.mark.asyncio
async def test_event_queue_returns_action_result_to_mixed_request(monkeypatch):
    queue = asyncio.PriorityQueue()
    monkeypatch.setattr(router, "event_queue", queue)
    monkeypatch.setattr(event_queue_module, "event_queue", queue)
    worker = asyncio.create_task(event_queue_module.event_worker())

    try:
        result = await router._enqueue_command_event(
            {
                "type": "fixed_command",
                "command": "test action",
                "handler": lambda: {"success": True, "verified": True},
            },
            collect_result=True,
        )
    finally:
        worker.cancel()
        try:
            await worker
        except asyncio.CancelledError:
            pass

    assert result == {"success": True, "verified": True}


def test_classifier_prompt_covers_chat_command_and_mixed_boundaries(monkeypatch):
    prompts = []
    labels = iter(["CHAT", "COMMAND", "MIXED"])

    def fake_post(url, json, timeout=None):
        prompts.append(json["prompt"])
        return FakeResponse(next(labels))

    monkeypatch.setattr(classifier_client.requests, "post", fake_post)

    assert classifier_client.classify(
        "tell me the formula of einstin energy equation"
    ) == "CHAT"
    assert classifier_client.classify(
        "what is open on my screen"
    ) == "COMMAND"
    assert classifier_client.classify(
        "open youtube and tell me which videos are visible"
    ) == "MIXED"

    prompt = prompts[0]
    assert "Tell me the formula for Einstein's mass-energy equation -> CHAT" in prompt
    assert "What is open on my screen? -> COMMAND" in prompt
    assert "Open YouTube and tell me which video titles are visible -> MIXED" in prompt
    assert "Current context is not itself a user instruction" in prompt


def test_mixed_decomposition_includes_browser_observation_example(monkeypatch):
    captured = {}
    response = (
        '{"command":"Open YouTube and inspect the currently visible page",'
        '"chat":"Report the video titles visible on the page."}'
    )

    def fake_post(url, json, timeout=None):
        captured["prompt"] = json["prompt"]
        return FakeResponse(response)

    monkeypatch.setattr(classifier_client.requests, "post", fake_post)
    parts = classifier_client.decompose_mixed(
        "Open YouTube and tell me which video titles are visible"
    )

    assert parts["command"] == "Open YouTube and inspect the currently visible page"
    assert parts["chat"] == "Report the video titles visible on the page."
    assert "Open YouTube and tell me which video titles are visible" in captured["prompt"]

