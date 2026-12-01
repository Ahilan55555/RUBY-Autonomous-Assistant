"""Input contracts for registered Ruby capabilities."""

REQUIRED_QUERY = {
    "query": {
        "type": "string",
        "required": True,
        "allow_empty": False,
    }
}

NO_PARAMETERS = {}

FILE_WRITE_QUERY = {
    "query": {
        **REQUIRED_QUERY["query"],
        "split": {
            "delimiter": "|",
            "maxsplit": 1,
            "parts": [
                {"name": "file_path", "allow_empty": False},
                {"name": "content", "allow_empty": True},
            ],
        },
    }
}

SCREEN_SCROLL_QUERY = {
    "query": {
        **REQUIRED_QUERY["query"],
        "allowed_values": ["up", "down"],
        "allow_integer": True,
    }
}

SCREEN_TYPE_QUERY = {
    "query": {
        **REQUIRED_QUERY["query"],
        "split": {
            "delimiter": "|",
            "maxsplit": 1,
            "parts": [
                {"name": "text_to_find", "allow_empty": False},
                {"name": "text_to_type", "allow_empty": True},
            ],
        },
    }
}


# Explicit contracts for supported actions still dispatched
# directly by core/intent_executor.py.
LEGACY_ACTION_CONTRACTS = {
    ("browser", "click_element"): REQUIRED_QUERY,
    ("open_app", "firefox"): NO_PARAMETERS,
    ("open_app", "sublime"): NO_PARAMETERS,

    ("open_website", "github"): NO_PARAMETERS,
    ("open_website", "youtube"): NO_PARAMETERS,

    ("file", "delete_folder"): REQUIRED_QUERY,

    ("project", "analyze"): NO_PARAMETERS,

    ("mouse", "move"): {
        "x": {"type": "number", "required": True},
        "y": {"type": "number", "required": True},
    },
    ("mouse", "click"): NO_PARAMETERS,

    ("keyboard", "type"): REQUIRED_QUERY,
    ("keyboard", "enter"): NO_PARAMETERS,
    ("keyboard", "hotkey"): {
        "query": {
            "type": "string",
            "required": True,
            "allow_empty": False,
            "split": {
                "delimiter": "|",
                "min_parts": 2,
                "allow_empty_parts": False,
            },
        }
    },

    ("window", "focus"): REQUIRED_QUERY,
    ("window", "close"): REQUIRED_QUERY,
    ("window", "minimize"): REQUIRED_QUERY,
    ("window", "maximize"): REQUIRED_QUERY,
    ("window", "list"): NO_PARAMETERS,
    ("window", "active"): NO_PARAMETERS,
}
