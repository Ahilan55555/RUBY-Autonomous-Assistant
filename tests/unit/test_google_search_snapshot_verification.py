from modules.agents.iterative_gui import BrowserStepVerifier
from modules.perception.manager import PerceptionManager


class FakeEditableText:
    def __init__(self, owner):
        self.owner = owner

    def getText(self, start, end):
        return self.owner.value


class FakeSearchNode:
    def __init__(self, value):
        self.value = value

    def queryEditableText(self):
        return FakeEditableText(self)

    def queryText(self):
        return FakeEditableText(self)


def make_search_observation(value, node=None):
    node = node or FakeSearchNode(value)
    return {
        "success": True,
        "identity_verified": True,
        "url": "https://www.google.com/",
        "accessibility_tree": [{
            "role": "combo box",
            "name": "Search",
            "states": ["showing", "visible", "enabled", "focused"],
            "node": node,
            "current_value": value,
        }],
        "accessibility_elements": [{
            "role": "combo box",
            "name": "Search",
            "states": ["showing", "visible", "enabled", "focused"],
            "node": node,
            "current_value": value,
        }],
    }


def test_search_snapshot_captures_empty_and_nonempty_values():
    empty = {"role": "combo box", "name": "Search", "node": FakeSearchNode("")}
    populated = {"role": "combo box", "name": "Search", "node": FakeSearchNode("math")}
    assert PerceptionManager._snapshot_search_input_value(empty) == ""
    assert PerceptionManager._snapshot_search_input_value(populated) == "math"


def test_search_snapshot_does_not_capture_non_search_or_password_fields():
    node = FakeSearchNode("secret or query")
    assert PerceptionManager._snapshot_search_input_value({
        "role": "password text", "name": "Password", "node": node,
    }) is None
    assert PerceptionManager._snapshot_search_input_value({
        "role": "entry", "name": "Email", "node": node,
    }) is None


def test_verifier_uses_observation_time_snapshots_for_same_live_node():
    verifier = BrowserStepVerifier()
    live_node = FakeSearchNode("")
    before = make_search_observation("", live_node)
    # Simulate the UI mutation after the before-observation was captured.
    live_node.value = "math"
    after = make_search_observation("math", live_node)

    result = verifier.verify_action(
        {"intent": "keyboard", "target": "type", "query": "math"},
        before,
        after,
        {"success": True, "action": "type"},
    )

    assert before["accessibility_tree"][0]["node"].value == "math"
    assert before["accessibility_tree"][0]["current_value"] == ""
    assert after["accessibility_tree"][0]["current_value"] == "math"
    assert result["status"] == "success", result


def test_verifier_accepts_only_explicit_verified_exact_value_noop():
    verifier = BrowserStepVerifier()
    before = make_search_observation("math")
    after = make_search_observation("math")

    accepted = verifier.verify_action(
        {"intent": "keyboard", "target": "type", "query": "math"},
        before,
        after,
        {
            "success": True,
            "action": "type",
            "already_present": True,
            "value_verified": True,
        },
    )
    rejected = verifier.verify_action(
        {"intent": "keyboard", "target": "type", "query": "math"},
        before,
        after,
        {"success": True, "action": "type"},
    )

    assert accepted["status"] == "success", accepted
    assert accepted["evidence"]["already_present"] is True
    assert rejected["status"] == "uncertain", rejected
