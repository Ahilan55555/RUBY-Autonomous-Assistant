from unittest.mock import Mock, patch

from core.mission import Mission
from core.pipeline_executor import PipelineExecutor
from core.step import Step
from modules.capabilities.screen.actions import ScreenCapability


def _make_capability():
    with patch("modules.capabilities.screen.actions.ReasoningAgent"), patch(
        "modules.capabilities.screen.actions.UIAgent"
    ):
        return ScreenCapability()


def test_observe_builds_a_parameterless_screen_observation_task():
    capability = _make_capability()
    plan = capability.build_plan(
        Step(intent="screen", target="observe"),
        Mission(goal="Observe my screen"),
    )

    assert plan is not None
    assert len(plan.tasks) == 1
    assert plan.tasks[0].capability == "screen.observe"
    assert plan.tasks[0].parameters == {}


def test_observe_uses_foreground_window_snapshot_not_stale_world_state():
    capability = _make_capability()
    capability.perception.observe_active_window = Mock(return_value={
        "success": True,
        "active_app": "gnome-terminal-server",
        "window": {
            "window_id": "44040202",
            "title": "ahilan@Ahilan-Victus: ~/ruby",
        },
        "elements": [
            {
                "name": "python main.py",
                "role": "text",
                "source": "ocr",
                "node": object(),
            },
            {
                "name": "Terminal",
                "role": "frame",
                "source": "accessibility",
            },
        ],
        "uncertainties": [],
    })

    with patch(
        "modules.capabilities.screen.actions.get_state",
        side_effect=AssertionError("Observe must not trust stale world state"),
    ):
        result = PipelineExecutor().run(
            capability,
            Step(intent="screen", target="observe"),
            Mission(goal="Observe my screen"),
        )

    assert result["success"] is True
    assert result["status"] == "verified"
    observation = result["result"]["observation"]
    assert observation["active_app"] == "gnome-terminal-server"
    assert observation["window"]["title"] == "ahilan@Ahilan-Victus: ~/ruby"
    assert "python main.py" in observation["visible_text"]
    assert observation["read_only"] is True
    capability.perception.observe_active_window.assert_called_once_with()


def test_observe_fails_closed_when_foreground_window_has_no_evidence():
    capability = _make_capability()
    capability.perception.observe_active_window = Mock(return_value={
        "success": False,
        "active_app": None,
        "window": {"window_id": "1", "title": "Unknown window"},
        "elements": [],
        "uncertainties": ["No accessibility frame or OCR text was collected."],
    })

    result = PipelineExecutor().run(
        capability,
        Step(intent="screen", target="observe"),
        Mission(goal="Observe my screen"),
    )

    assert result["success"] is False
    assert result["status"] == "failed"
    assert "foreground window" in result["error"].lower()


def test_screen_observe_execution_does_not_invoke_mouse_or_keyboard_actions():
    capability = _make_capability()
    task = Mock()
    task.capability = "screen.observe"
    task.parameters = {}

    with patch("modules.capabilities.screen.actions.scroll") as scroll_mock, patch(
        "modules.capabilities.screen.actions.click_text"
    ) as click_mock, patch(
        "modules.capabilities.screen.actions.type_at_text"
    ) as type_mock, patch(
        "modules.capabilities.screen.actions.double_click_text"
    ) as double_click_mock, patch(
        "modules.capabilities.screen.actions.right_click_text"
    ) as right_click_mock:
        execution = capability.execute(task, Mission())

    assert execution["success"] is True
    assert execution["read_only"] is True
    scroll_mock.assert_not_called()
    click_mock.assert_not_called()
    type_mock.assert_not_called()
    double_click_mock.assert_not_called()
    right_click_mock.assert_not_called()
