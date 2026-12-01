import core.intent_executor as executor


def test_invalid_action_is_rejected_before_capability_lookup(monkeypatch):
    recorded = {}

    monkeypatch.setattr(
        executor,
        "has_capability",
        lambda *args: (_ for _ in ()).throw(
            AssertionError("Capability lookup happened too early")
        ),
    )

    monkeypatch.setattr(
        executor,
        "record_execution",
        lambda task, result: recorded.update(result=result),
    )

    monkeypatch.setattr(
        executor,
        "record_strategy",
        lambda *args: None,
    )

    result = executor.execute_intent({
        "intent": "file",
        "target": "read",
        "query": "",
    })

    assert result["success"] is False
    assert result["status"] == "rejected_before_execution"
    assert recorded["result"] == result
