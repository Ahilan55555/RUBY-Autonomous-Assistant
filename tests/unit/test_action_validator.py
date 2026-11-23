import pytest

from modules.agents.action_validator import ActionValidator


SCHEMAS = {
    ("file", "read"): {
        "query": {
            "type": "string",
            "required": True,
            "allow_empty": False,
        }
    },
    ("file", "write"): {
        "query": {
            "type": "string",
            "required": True,
            "allow_empty": False,
            "split": {
                "delimiter": "|",
                "maxsplit": 1,
                "parts": [
                    {"name": "file_path", "allow_empty": False},
                    {"name": "content", "allow_empty": True},
                ],
            },
        }
    },
    ("screen", "type_at_text"): {
        "query": {
            "type": "string",
            "required": True,
            "allow_empty": False,
            "split": {
                "delimiter": "|",
                "maxsplit": 1,
                "parts": [
                    {"name": "text_to_find", "allow_empty": False},
                    {"name": "text_to_type", "allow_empty": True},
                ],
            },
        }
    },
    ("screen", "scroll"): {
        "query": {
            "type": "string",
            "required": True,
            "allow_empty": False,
            "allowed_values": ["up", "down"],
            "allow_integer": True,
        }
    },
    ("terminal", "pwd"): {},
}


def fake_definition_getter(intent, target):
    schema = SCHEMAS.get((intent, target))

    if schema is None:
        return None

    return {
        "intent": intent,
        "target": target,
        "parameters": schema,
    }


@pytest.fixture
def validator():
    return ActionValidator(
        definition_getter=fake_definition_getter
    )


def test_valid_file_read(validator):
    result = validator.validate({
        "intent": "file",
        "target": "read",
        "query": "/tmp/notes.txt",
    })

    assert result["valid"] is True


def test_missing_required_query_is_rejected(validator):
    result = validator.validate({
        "intent": "file",
        "target": "read",
    })

    assert result["valid"] is False
    assert result["status"] == "invalid"


def test_whitespace_query_is_rejected(validator):
    result = validator.validate({
        "intent": "file",
        "target": "read",
        "query": "   ",
    })

    assert result["valid"] is False


def test_file_write_accepts_empty_content(validator):
    result = validator.validate({
        "intent": "file",
        "target": "write",
        "query": "/tmp/empty.txt|",
    })

    assert result["valid"] is True


@pytest.mark.parametrize(
    "query",
    ["", "|Hello", "/tmp/file.txt"],
)
def test_invalid_file_write_format_is_rejected(validator, query):
    result = validator.validate({
        "intent": "file",
        "target": "write",
        "query": query,
    })

    assert result["valid"] is False


def test_type_at_text_allows_empty_typed_text(validator):
    result = validator.validate({
        "intent": "screen",
        "target": "type_at_text",
        "query": "Search box|",
    })

    assert result["valid"] is True


def test_type_at_text_requires_target(validator):
    result = validator.validate({
        "intent": "screen",
        "target": "type_at_text",
        "query": "|hello",
    })

    assert result["valid"] is False


@pytest.mark.parametrize("query", ["up", "down", "5", "-3"])
def test_scroll_accepts_valid_values(validator, query):
    result = validator.validate({
        "intent": "screen",
        "target": "scroll",
        "query": query,
    })

    assert result["valid"] is True


def test_scroll_rejects_invalid_value(validator):
    result = validator.validate({
        "intent": "screen",
        "target": "scroll",
        "query": "sideways",
    })

    assert result["valid"] is False


def test_no_parameter_capability_accepts_missing_query(validator):
    result = validator.validate({
        "intent": "terminal",
        "target": "pwd",
    })

    assert result["valid"] is True


def test_unknown_capability_is_rejected(validator):
    result = validator.validate({
        "intent": "unknown",
        "target": "execute",
    })

    assert result["status"] == "unsupported"


def test_missing_schema_is_not_treated_as_valid():
    validator = ActionValidator(
        definition_getter=lambda intent, target: {
            "intent": intent,
            "target": target,
            "parameters": None,
        }
    )

    result = validator.validate({
        "intent": "plugin",
        "target": "action",
    })

    assert result["valid"] is False
    assert result["status"] == "unvalidated"


def test_non_string_query_is_rejected(validator):
    result = validator.validate({
        "intent": "file",
        "target": "read",
        "query": 123,
    })

    assert result["valid"] is False


def test_missing_intent_is_rejected(validator):
    result = validator.validate({
        "target": "read",
        "query": "/tmp/file.txt",
    })

    assert result["valid"] is False
