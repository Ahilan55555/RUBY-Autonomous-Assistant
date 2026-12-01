
from unittest.mock import patch

from modules.agents.ui_agent import UIAgent


def make_agent():
    # Avoid initializing unrelated perception and reasoning systems.
    return UIAgent.__new__(UIAgent)


def test_valid_bounds():
    agent = make_agent()

    with (
        patch(
            "modules.agents.ui_agent.move_mouse"
        ) as move_mouse,
        patch(
            "modules.agents.ui_agent.left_click"
        ) as left_click,
        patch(
            "PIL.Image.open"
        ) as image_open,
    ):
        image_open.return_value.__enter__.return_value.size = (
            1920,
            1080,
        )

        element = {
            "name": "Search",
            "bounds": {
                "x": 100,
                "y": 200,
                "width": 80,
                "height": 40,
            },
        }

        result = agent.click(element)

        assert result["success"] is True
        assert (result["x"], result["y"]) == (140, 220)
        move_mouse.assert_called_once_with(140, 220)
        left_click.assert_called_once()

    print("PASS: valid bounds permit the expected click")


def test_invalid_bounds_do_not_move_or_click():
    agent = make_agent()

    invalid_elements = [
        None,
        {},
        {"bounds": None},
        {"bounds": {"x": 10, "y": 20, "width": 0, "height": 10}},
        {"bounds": {"x": 10, "y": 20, "width": 10, "height": -1}},
        {"bounds": {"x": "10", "y": 20, "width": 10, "height": 10}},
        {"bounds": {"x": True, "y": 20, "width": 10, "height": 10}},
        {"bounds": {"x": 3000, "y": 20, "width": 10, "height": 10}},
        {"bounds": {"x": 10, "y": 2000, "width": 10, "height": 10}},
        {"bounds": {"x": 10, "y": 20, "width": 10}},
    ]

    for element in invalid_elements:
        with (
            patch(
                "modules.agents.ui_agent.move_mouse"
            ) as move_mouse,
            patch(
                "modules.agents.ui_agent.left_click"
            ) as left_click,
            patch(
                "PIL.Image.open"
            ) as image_open,
        ):
            image_open.return_value.__enter__.return_value.size = (
                1920,
                1080,
            )

            result = agent.click(element)

            assert result["success"] is False, element
            move_mouse.assert_not_called()
            left_click.assert_not_called()

    print("PASS: invalid bounds prevent clicks and mouse movement")


def test_hover_rejects_invalid_bounds():
    agent = make_agent()

    with (
        patch(
            "modules.agents.ui_agent.move_mouse"
        ) as move_mouse,
        patch(
            "PIL.Image.open"
        ) as image_open,
    ):
        image_open.return_value.__enter__.return_value.size = (
            1920,
            1080,
        )

        result = agent.hover({
            "bounds": {
                "x": -100,
                "y": 20,
                "width": 10,
                "height": 10,
            }
        })

        assert result["success"] is False
        move_mouse.assert_not_called()

    print("PASS: invalid bounds prevent hovering")


def test_missing_screen_image_rejects_interaction():
    agent = make_agent()

    element = {
        "bounds": {
            "x": 10,
            "y": 20,
            "width": 30,
            "height": 40,
        }
    }

    with (
        patch(
            "modules.agents.ui_agent.move_mouse"
        ) as move_mouse,
        patch(
            "modules.agents.ui_agent.left_click"
        ) as left_click,
        patch(
            "PIL.Image.open",
            side_effect=OSError("screen image unavailable"),
        ),
    ):
        result = agent.click(element)

        assert result["success"] is False
        move_mouse.assert_not_called()
        left_click.assert_not_called()

    print("PASS: unavailable screen dimensions reject interaction")


if __name__ == "__main__":
    test_valid_bounds()
    test_invalid_bounds_do_not_move_or_click()
    test_hover_rejects_invalid_bounds()
    test_missing_screen_image_rejects_interaction()

    print("\nAll UIAgent bounds tests passed.")

