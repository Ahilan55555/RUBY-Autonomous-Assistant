from modules.agents.iterative_gui import BrowserStepVerifier


def test_focus_verifier_reads_raw_accessibility_tree_not_display_name_inputs():
    observation = {
        "success": True,
        "identity_verified": True,
        "inputs": ["Search"],
        "accessibility_tree": [
            {
                "role": "combo box",
                "name": "Search",
                "states": ["showing", "visible", "enabled", "focused"],
            }
        ],
    }
    assert BrowserStepVerifier._focused_input(observation) is True


def test_focus_verifier_accepts_text_input_role_aliases():
    for role in ("text_input", "text input", "entry", "searchbox", "textbox"):
        observation = {
            "accessibility_tree": [
                {"role": role, "name": "Search", "states": ["focused"]}
            ]
        }
        assert BrowserStepVerifier._focused_input(observation) is True, role


def test_focus_verifier_does_not_infer_focus_from_input_name_only():
    observation = {"inputs": ["Search"], "accessibility_tree": []}
    assert BrowserStepVerifier._focused_input(observation) is False


def test_focus_verifier_rejects_unfocused_input():
    observation = {
        "accessibility_tree": [
            {"role": "combo box", "name": "Search", "states": ["visible", "enabled"]}
        ]
    }
    assert BrowserStepVerifier._focused_input(observation) is False


def test_focus_verifier_rejects_focused_non_input_control():
    observation = {
        "accessibility_tree": [
            {"role": "push button", "name": "Search", "states": ["focused"]}
        ]
    }
    assert BrowserStepVerifier._focused_input(observation) is False


def test_click_action_verifies_focus_from_accessibility_tree():
    verifier = BrowserStepVerifier()
    before = {
        "success": True,
        "identity_verified": True,
        "url": "https://www.youtube.com/",
        "accessibility_tree": [],
    }
    after = {
        "success": True,
        "identity_verified": True,
        "url": "https://www.youtube.com/",
        "inputs": ["Search"],
        "accessibility_tree": [
            {
                "role": "combo box",
                "name": "Search",
                "states": ["showing", "visible", "enabled", "focused"],
            }
        ],
    }
    result = verifier.verify_action(
        {"intent": "browser", "target": "click_element", "query": "text_input|Search"},
        before,
        after,
        {"success": True, "verified": False},
    )
    assert result["status"] == "success"
