import pytest

from configs import settings
from modules.llm import chat_client, classifier_client, ollama_client, warmup


def _fake_response(payload):
    class Response:
        def json(self):
            return payload
    return Response()


def test_qwen35_is_the_shared_planner_and_chat_model():
    assert settings.OLLAMA_MODEL == "qwen3.5:9b-q4_K_M"
    assert settings.OLLAMA_PLANNER_THINK is True
    assert settings.OLLAMA_CHAT_THINK is False


def test_planner_uses_qwen35_thinking_and_json_mode(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout=None):
        captured["url"] = url
        captured["payload"] = json
        return _fake_response({"response": '{"goal":"test","tasks":[]}'})

    monkeypatch.setattr(ollama_client.requests, "post", fake_post)
    result = ollama_client.ask_llm("test goal")

    assert result == '{"goal":"test","tasks":[]}'
    assert captured["payload"]["model"] == settings.OLLAMA_MODEL
    assert captured["payload"]["think"] is True
    assert captured["payload"]["format"] == "json"
    assert captured["payload"]["options"]["num_ctx"] == settings.OLLAMA_NUM_CTX


def test_chat_uses_qwen35_without_thinking_trace(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout=None):
        captured["payload"] = json
        return _fake_response({"response": "Hello from Ruby."})

    monkeypatch.setattr(chat_client.requests, "post", fake_post)
    result = chat_client.ask_chat("hello")

    assert result == "Hello from Ruby."
    assert captured["payload"]["model"] == settings.OLLAMA_MODEL
    assert captured["payload"]["think"] is False
    assert captured["payload"]["options"]["num_ctx"] == settings.OLLAMA_NUM_CTX


def test_classifier_stays_on_llama32(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout=None):
        captured["payload"] = json
        return _fake_response({"response": "COMMAND"})

    monkeypatch.setattr(classifier_client.requests, "post", fake_post)
    result = classifier_client.classify("open Firefox")

    assert result == "COMMAND"
    assert settings.OLLAMA_CLASSIFIER_MODEL == "llama3.2:3b"
    assert captured["payload"]["model"] == "llama3.2:3b"


def test_warmup_uses_configured_models(monkeypatch):
    captured = []

    def fake_post(url, json, timeout=None):
        captured.append(json)
        return _fake_response({"response": "ok"})

    monkeypatch.setattr(warmup.requests, "post", fake_post)
    warmup.warmup_models()

    assert [item["model"] for item in captured] == [
        settings.OLLAMA_MODEL,
        settings.OLLAMA_CLASSIFIER_MODEL,
    ]
    assert settings.OLLAMA_WARMUP_MODELS == tuple(item["model"] for item in captured)


def test_planner_forwards_the_complete_request_prompt_without_legacy_prefix(monkeypatch):
    captured = {}
    prompt = (
        "You are Ruby's Runtime V2 planner.\n"
        "AVAILABLE RUNTIME CAPABILITIES: browser/open_url, screen/observe.\n"
        "Return JSON using the status/goal/tasks schema."
    )

    def fake_post(url, json, timeout=None):
        captured["payload"] = json
        captured["timeout"] = timeout
        return _fake_response({"response": '{"status":"unsupported","message":"test"}'})

    monkeypatch.setattr(ollama_client.requests, "post", fake_post)
    result = ollama_client.ask_llm(prompt)

    assert result == '{"status":"unsupported","message":"test"}'
    assert captured["payload"]["prompt"] == prompt
    assert captured["payload"]["prompt"] != (
        f"{ollama_client.SYSTEM_PROMPT}\n\nUser: {prompt}"
    )
    assert captured["timeout"] == (10, 180)


def test_planner_reports_empty_generation_metadata(monkeypatch, capsys):
    payload = {
        "response": "",
        "thinking": "internal reasoning was generated",
        "done_reason": "length",
        "prompt_eval_count": 9000,
        "eval_count": 512,
        "total_duration": 123000000000,
    }

    def fake_post(url, json, timeout=None):
        return _fake_response(payload)

    monkeypatch.setattr(ollama_client.requests, "post", fake_post)

    with pytest.raises(RuntimeError, match="done_reason='length'"):
        ollama_client.ask_llm("return a plan")

    output = capsys.readouterr().out
    assert "[Ollama generation]" in output
    assert "thinking_chars" in output

