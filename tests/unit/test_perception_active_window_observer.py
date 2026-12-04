from types import SimpleNamespace
from unittest.mock import patch

from modules.perception.manager import PerceptionManager


def test_active_window_observation_maps_exact_frame_and_passes_window_id_to_ocr():
    title = "Research - Mozilla Firefox"
    app = SimpleNamespace(name="Firefox")
    frame = object()
    text_node = object()
    button_node = object()

    def fake_get_ui_elements(node):
        if node is app:
            return [{
                "role": "frame",
                "name": title,
                "node": frame,
            }]
        if node is frame:
            return [
                {
                    "role": "paragraph",
                    "name": "A visible research paragraph",
                    "bounds": {"x": 10, "y": 20, "width": 500, "height": 60},
                    "states": ["showing"],
                    "node": text_node,
                },
                {
                    "role": "push button",
                    "name": "Open menu",
                    "bounds": {"x": 520, "y": 20, "width": 80, "height": 30},
                    "states": ["showing", "enabled"],
                    "node": button_node,
                },
            ]
        return []

    ocr_elements = [{
        "source": "ocr",
        "name": "Canvas label",
        "role": "text",
        "bounds": {"x": 30, "y": 120, "width": 100, "height": 20},
        "node": None,
    }]

    with patch(
        "modules.perception.manager.get_active_window_info",
        return_value={"success": True, "window_id": "0x1234", "title": title},
    ), patch(
        "modules.perception.manager.subprocess.run",
        return_value=SimpleNamespace(
            returncode=0,
            stdout="0x1234 0 host Firefox.Firefox Research - Mozilla Firefox\n",
            stderr="",
        ),
    ), patch(
        "modules.perception.manager.get_desktop",
        return_value=[app],
    ), patch(
        "modules.perception.manager.get_ui_elements",
        side_effect=fake_get_ui_elements,
    ), patch(
        "modules.perception.manager.observe_ocr",
        return_value=ocr_elements,
    ) as ocr_mock, patch(
        "modules.perception.manager.merge",
        side_effect=lambda elements: elements,
    ):
        result = PerceptionManager().observe_active_window()

    assert result["success"] is True
    assert result["active_app"] == "Firefox"
    assert result["window"]["window_id"] == "0x1234"
    observed_names = [element["name"] for element in result["elements"]]
    assert "A visible research paragraph" in observed_names
    assert "Open menu" in observed_names
    assert "Canvas label" in observed_names
    ocr_mock.assert_called_once_with(
        application="Firefox",
        document=frame,
        window_id="0x1234",
    )


def test_active_window_observation_does_not_reuse_an_unmatched_background_app():
    title = "ahilan@Ahilan-Victus: ~/ruby"
    background_browser = SimpleNamespace(name="Firefox")
    background_frame = object()
    ocr_elements = [{
        "source": "ocr",
        "name": "python main.py",
        "role": "text",
        "bounds": {"x": 10, "y": 10, "width": 180, "height": 24},
        "node": None,
    }]

    def fake_get_ui_elements(node):
        if node is background_browser:
            return [{
                "role": "frame",
                "name": "Unrelated browser tab - Mozilla Firefox",
                "node": background_frame,
            }]
        return []

    with patch(
        "modules.perception.manager.get_active_window_info",
        return_value={"success": True, "window_id": "0x9876", "title": title},
    ), patch(
        "modules.perception.manager.subprocess.run",
        return_value=SimpleNamespace(
            returncode=0,
            stdout="0x9876 0 host gnome-terminal-server.Gnome-terminal "
                   "ahilan@Ahilan-Victus: ~/ruby\n",
            stderr="",
        ),
    ), patch(
        "modules.perception.manager.get_desktop",
        return_value=[background_browser],
    ), patch(
        "modules.perception.manager.get_ui_elements",
        side_effect=fake_get_ui_elements,
    ), patch(
        "modules.perception.manager.observe_ocr",
        return_value=ocr_elements,
    ) as ocr_mock, patch(
        "modules.perception.manager.merge",
        side_effect=lambda elements: elements,
    ):
        result = PerceptionManager().observe_active_window()

    assert result["success"] is True
    assert result["active_app"] == "Gnome-terminal"
    assert result["window"]["title"] == title
    assert [element["name"] for element in result["elements"]] == ["python main.py"]
    assert any("exactly matched" in item for item in result["uncertainties"])
    ocr_mock.assert_called_once_with(
        application=None,
        document=None,
        window_id="0x9876",
    )


def test_active_window_observation_fails_closed_when_window_lookup_fails():
    with patch(
        "modules.perception.manager.get_active_window_info",
        return_value={"success": False, "error": "xdotool unavailable"},
    ), patch(
        "modules.perception.manager.get_desktop",
    ) as desktop_mock, patch(
        "modules.perception.manager.observe_ocr",
    ) as ocr_mock:
        result = PerceptionManager().observe_active_window()

    assert result["success"] is False
    assert result["elements"] == []
    desktop_mock.assert_not_called()
    ocr_mock.assert_not_called()
