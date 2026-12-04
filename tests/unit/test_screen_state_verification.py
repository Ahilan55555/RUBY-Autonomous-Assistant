from unittest.mock import patch

from modules.agents.ui_agent import UIAgent
from modules.capabilities.screen.actions import ScreenCapability


def button(name, bounds=None, states=None):
    return {
        "name": name,
        "role": "push button",
        "bounds": bounds or {"x": 100, "y": 200, "width": 40, "height": 40},
        "states": states if states is not None else ["showing", "visible", "enabled"],
    }


def capability_with_pause_record():
    capability = ScreenCapability.__new__(ScreenCapability)
    capability.last_execution = {
        "kind": "accessible_click",
        "requested_target": "Pause",
        "element_name": "Pause (k)",
        "element_role": "push button",
        "element_bounds": {"x": 100, "y": 200, "width": 40, "height": 40},
        "execution_success": True,
    }
    return capability


def test_pause_is_verified_only_when_same_control_changes_to_play():
    capability = capability_with_pause_record()
    result = capability.apply_result(None, capability.decide([button("Play (k)")], None))
    assert result["verified"] is True, result
    assert result["evidence"]["control_before"] == "Pause (k)"
    assert result["evidence"]["control_after"] == "Play (k)"


def test_pause_is_not_verified_when_pause_remains():
    capability = capability_with_pause_record()
    result = capability.apply_result(None, capability.decide([button("Pause (k)")], None))
    assert result["verified"] is False, result


def test_play_at_a_different_position_does_not_verify_pause():
    capability = capability_with_pause_record()
    other = button("Play (k)", bounds={"x": 800, "y": 700, "width": 40, "height": 40})
    result = capability.apply_result(None, capability.decide([other], None))
    assert result["verified"] is None, result


def test_hidden_or_disabled_play_control_does_not_verify_pause():
    capability = capability_with_pause_record()
    hidden = button("Play (k)", states=["visible", "enabled"])
    result = capability.apply_result(None, capability.decide([hidden], None))
    assert result["verified"] is None, result


def test_non_media_click_is_not_claimed_verified():
    capability = capability_with_pause_record()
    capability.last_execution["element_name"] = "Search"
    result = capability.apply_result(None, capability.decide([button("Search")], None))
    assert result["verified"] is None, result


def test_ui_agent_click_reports_verification_pending_not_false():
    agent = UIAgent.__new__(UIAgent)
    element = {"name": "Pause (k)", "bounds": {"x": 100, "y": 200, "width": 40, "height": 40}}
    with (
        patch.object(UIAgent, "_get_valid_element_center", return_value=(120, 220)),
        patch("modules.agents.ui_agent.move_mouse"),
        patch("modules.agents.ui_agent.left_click"),
    ):
        result = agent.click(element)
    assert result["success"] is True
    assert result["verified"] is None
