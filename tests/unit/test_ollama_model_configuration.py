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
