from modules.agents.iterative_gui import BrowserStepVerifier


def _observation(state, role="combo box"):
    return {
        "success": True,
        "identity_verified": True,
        "inputs": ["Search"],
        "accessibility_tree": [
            {"role": role, "name": "Search", "states": [state]}
        ],
    }


def test_accepts_plain_focused_state():
    assert BrowserStepVerifier._focused_input(_observation("focused")) is True


def test_accepts_real_pyatspi_enum_string():
    state = "<enum ATSPI_STATE_FOCUSED of type Atspi.StateType>"
    assert BrowserStepVerifier._focused_input(_observation(state)) is True


def test_accepts_dotted_enum_string():
    assert BrowserStepVerifier._focused_input(
        _observation("Atspi.StateType.FOCUSED")
    ) is True


def test_rejects_not_focused_enum():
    state = "<enum ATSPI_STATE_NOT_FOCUSED of type Atspi.StateType>"
    assert BrowserStepVerifier._focused_input(_observation(state)) is False


def test_does_not_infer_focus_from_input_name_only():
    observation = {"inputs": ["Search"], "accessibility_tree": []}
    assert BrowserStepVerifier._focused_input(observation) is False


def test_rejects_focused_non_input_control():
    assert BrowserStepVerifier._focused_input(
        _observation("<enum ATSPI_STATE_FOCUSED of type Atspi.StateType>", "push button")
    ) is False


def test_click_action_verifies_real_atspi_focus():
    before = {
        "success": True,
        "identity_verified": True,
        "url": "https://www.youtube.com/",
        "accessibility_tree": [],
    }
    after = _observation(
        "<enum ATSPI_STATE_FOCUSED of type Atspi.StateType>"
    )
    after["url"] = "https://www.youtube.com/"

    result = BrowserStepVerifier().verify_action(
        {
            "intent": "browser",
            "target": "click_element",
            "query": "text_input|Search",
        },
        before,
        after,
        {"success": True, "verified": False},
    )
    assert result["status"] == "success"
