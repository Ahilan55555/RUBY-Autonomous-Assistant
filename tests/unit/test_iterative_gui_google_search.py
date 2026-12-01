from modules.agents.iterative_gui import BrowserStepVerifier


def make_observation(url):
    return {
        "success": True,
        "identity_verified": True,
        "url": url,
        "buttons": [],
        "visible_text": [],
        "page_text": [],
    }


def test_google_enter_is_verified_for_matching_query():
    verifier = BrowserStepVerifier()

    result = verifier.verify_action(
        {
            "intent": "keyboard",
            "target": "enter",
            "query": "math",
        },
        make_observation("https://www.google.com/"),
        make_observation("https://www.google.com/search?q=math"),
        {"success": True},
    )

    assert result["status"] == "success", result


def test_google_enter_rejects_wrong_query():
    verifier = BrowserStepVerifier()

    result = verifier.verify_action(
        {
            "intent": "keyboard",
            "target": "enter",
            "query": "math",
        },
        make_observation("https://www.google.com/"),
        make_observation("https://www.google.com/search?q=physics"),
        {"success": True},
    )

    assert result["status"] != "success", result


def make_completed_search_session(query):
    return {
        "completed_steps": [
            {
                "task": {
                    "intent": "keyboard",
                    "target": "enter",
                    "query": query,
                },
                "verification": {"status": "success"},
            }
        ]
    }


def test_google_search_goal_is_verified():
    verifier = BrowserStepVerifier()

    result = verifier.verify_goal(
        "Search math on Google",
        make_observation("https://www.google.com/search?q=math"),
        make_completed_search_session("math"),
    )

    assert result["status"] == "success", result


def test_google_goal_rejects_results_for_a_different_completed_query():
    verifier = BrowserStepVerifier()

    result = verifier.verify_goal(
        "Search math on Google",
        make_observation("https://www.google.com/search?q=physics"),
        make_completed_search_session("math"),
    )

    assert result["status"] != "success", result


def test_google_homepage_is_not_a_completed_search():
    verifier = BrowserStepVerifier()

    result = verifier.verify_goal(
        "Search math on Google",
        make_observation("https://www.google.com/"),
        {},
    )

    assert result["status"] != "success", result


class FakeEditableNode:
    """Small stand-in for an AT-SPI editable-text node."""

    def __init__(self, value):
        self.value = value

    def queryEditableText(self):
        return self

    def getText(self, start, end):
        return self.value


def make_focused_input_observation(
    url,
    value,
    name="Search",
    visible_text=None,
):
    observation = make_observation(url)
    observation["visible_text"] = visible_text or []
    observation["inputs"] = [name]
    observation["accessibility_tree"] = [
        {
            "role": "entry",
            "name": name,
            "states": [
                "showing",
                "visible",
                "enabled",
                "focused",
            ],
            "node": FakeEditableNode(value),
        }
    ]
    return observation


def test_keyboard_type_verifies_actual_focused_input_value():
    verifier = BrowserStepVerifier()

    result = verifier.verify_action(
        {
            "intent": "keyboard",
            "target": "type",
            "query": "math",
        },
        make_focused_input_observation(
            "https://www.google.com/",
            "",
        ),
        make_focused_input_observation(
            "https://www.google.com/",
            "math",
        ),
        {"success": True},
    )

    assert result["status"] == "success", result


def test_keyboard_type_rejects_phrase_found_only_in_page_text():
    verifier = BrowserStepVerifier()

    result = verifier.verify_action(
        {
            "intent": "keyboard",
            "target": "type",
            "query": "math",
        },
        make_focused_input_observation(
            "https://www.google.com/",
            "",
        ),
        make_focused_input_observation(
            "https://www.google.com/",
            "",
            visible_text=["math", "Suggested search: math"],
        ),
        {"success": True},
    )

    assert result["status"] != "success", result


def test_keyboard_type_rejects_focus_moving_to_another_input():
    verifier = BrowserStepVerifier()

    result = verifier.verify_action(
        {
            "intent": "keyboard",
            "target": "type",
            "query": "math",
        },
        make_focused_input_observation(
            "https://www.google.com/",
            "",
            name="Search",
        ),
        make_focused_input_observation(
            "https://www.google.com/",
            "math",
            name="Address bar",
            visible_text=["math"],
        ),
        {"success": True},
    )

    assert result["status"] != "success", result


def test_keyboard_type_verifies_value_even_if_autocomplete_moves_focus():
    verifier = BrowserStepVerifier()
    before = make_focused_input_observation(
        "https://www.google.com/", "", name="Search"
    )
    after = make_focused_input_observation(
        "https://www.google.com/", "math", name="Search"
    )
    after["accessibility_tree"][0]["states"] = [
        "showing", "visible", "enabled"
    ]

    result = verifier.verify_action(
        {"intent": "keyboard", "target": "type", "query": "math"},
        before,
        after,
        {"success": True},
    )

    assert result["status"] == "success", result
